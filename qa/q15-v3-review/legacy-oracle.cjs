'use strict';

// Offline donor characterization, confined to invented fixtures.
// This file is outside Android assets and does not use GFStorage or Android.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {readFileSync} = require('node:fs');
const {resolve} = require('node:path');

const root = resolve(__dirname, '../..');
const assets = 'android-mvp3/app/src/main/assets/www';
const forecastPath = assets + '/modules/GFForecast_v0.1.3/src/gfforecast.js';
const adapterPath = assets + '/modules/GFForecast_v0.1.3/src/gfforecast_storage_adapter.js';
const rinfastPath = assets + '/shared/RinfastEngine_v0.3.0_UNMODIFIED.js';
const forecast = require(resolve(root, forecastPath));
const rinfast = require(resolve(root, rinfastPath));
const expectedHashes = {
  [forecastPath]: 'a788b315305cd1692823ecf97ab2f706859f34150c1255392a623e92b03ef4c1',
  [adapterPath]: '2270b63f1b662de2b63de6bdd500bb81ba8dad03ec0a7b3958b73f32f95c16bd',
  [rinfastPath]: '9bdc65e84c1ff3930afe554779bd6c7537bac1b04b71fc5095b654d617d5d30f',
};

const results = [];
function check(id, run) {
  try {
    results.push({id, status: 'PASS', ...run()});
  } catch (error) {
    results.push({id, status: 'FAIL', error: error.message});
    process.exitCode = 1;
  }
}

check('Q15-LEGACY-PINS', () => {
  const hashes = {};
  for (const [path, expected] of Object.entries(expectedHashes)) {
    const actual = createHash('sha256').update(readFileSync(resolve(root, path))).digest('hex');
    assert.equal(actual, expected, path);
    hashes[path] = actual;
  }
  assert.equal(forecast.VERSION, '0.1.2');
  assert.equal(rinfast.ENGINE_VERSION, '0.3.0');
  return {hashes, versions: {forecast: forecast.VERSION, rinfast: rinfast.ENGINE_VERSION}};
});

check('Q15-LEGACY-Q07-DONOR-PARITY', () => {
  const overlayPath = 'qa-transfer/q07/Q07_SOURCE_ONLY_OVERLAY_20261124.patch';
  const overlay = readFileSync(resolve(root, overlayPath), 'utf8');
  const overlayLines = overlay.split('\n');
  const marker = overlayLines.findIndex(line => line.startsWith('+/* Q07 uses the donor'));
  assert.notEqual(marker, -1);
  const end = overlayLines.indexOf('+</script>', marker + 1);
  assert.notEqual(end, -1);
  const addedLines = overlayLines.slice(marker + 1, end);
  assert.ok(addedLines.every(line => line.startsWith('+')));
  assert.equal(addedLines.at(-1), '+', 'The HTML wrapper adds one newline');
  const embedded = addedLines.slice(0, -1).map(line => line.slice(1)).join('\n') + '\n';
  assert.equal(embedded, readFileSync(resolve(root, rinfastPath), 'utf8'));
  return {overlayPath, firstOverlayLine: marker + 2, lastOverlayLine: end - 1, wrapperNewlines: 1};
});

const minute = 60_000;
const now = Date.parse('2026-11-29T11:00:00Z');
const instant = delta => new Date(now + delta * minute).toISOString();
const baseline = 7.4;
const isf = 2.2;
const carbRatio = 18;
const mealTau = 82;
const duration = 300;
const peak = 75;
const rapidEffectTau = 112.5;
const driftTau = 35;
const tolerance = 0.00500001;

// The oracle uses numerical integration of independently normalized densities.
// It does not call either donor or use either donor's closed-form cumulative curve.
function integrate(density, start, end) {
  const segments = 1200;
  const width = (end - start) / segments;
  let total = (density(start) + density(end)) / 2;
  for (let i = 1; i < segments; i++) {
    total += density(start + i * width);
  }
  return total * width;
}

const rapidWeight = t => t * (1 - t / duration) * Math.exp(-t / rapidEffectTau);
const rapidNormalizingIntegral = integrate(rapidWeight, 0, duration);
const rapidDensity = t => rapidWeight(t) / rapidNormalizingIntegral;
const foodDensity = t => t * Math.exp(-t / mealTau) / (mealTau ** 2);

function rapidAt(t) {
  return t >= duration ? 0 : rapidDensity(t);
}

function expectedPoint(horizon, {slope, rapid, food}) {
  const rapidStart = rapid.reduce((sum, event) => sum - event.units * isf * rapidAt(event.age), 0);
  const foodStart = food.reduce((sum, event) => sum + event.carbsG * isf / carbRatio * foodDensity(event.age), 0);
  const rapidDelta = rapid.reduce((sum, event) => {
    const start = Math.min(event.age, duration);
    const end = Math.min(start + horizon, duration);
    return sum - event.units * isf * integrate(rapidDensity, start, end);
  }, 0);
  const foodDelta = food.reduce((sum, event) => {
    return sum + event.carbsG * isf / carbRatio * integrate(foodDensity, event.age, event.age + horizon);
  }, 0);
  const residual = slope - rapidStart - foodStart;
  return baseline + residual * integrate(t => Math.exp(-t / driftTau), 0, horizon) + rapidDelta + foodDelta;
}

function fixture({slope, rapid, food, basal = [], conditions}) {
  const readings = [-45, -40, -35, -30, -25, -20, -15, -10, -5, 0].map(offset => ({
    measuredAt: instant(offset),
    receivedAt: instant(offset),
    glucoseMmol: baseline + slope * offset,
    sourceId: 'invented-source',
    sensorId: 'invented-sensor',
    patientId: 'invented-profile',
  }));
  return {
    nowIso: instant(0),
    sourceIsComplete: true,
    readings,
    injections: [...rapid, ...basal].map(item => ({
      id: item.id,
      status: 'confirmed',
      insulinId: item.insulinId ?? 'rinfast',
      administeredAt: instant(-item.age),
      units: item.units,
    })),
    meals: food.map(item => ({
      id: item.id,
      status: 'confirmed',
      eatenAt: instant(-item.age),
      carbsG: item.carbsG,
    })),
    settings: {isfMmolPerUnit: isf, carbRatioGPerUnit: carbRatio, mealTauMin: mealTau},
    conditions,
    rinfastEngine: rinfast,
  };
}

const rapidA = {id: 'invented-injection-a', age: 26, units: 0.5};
const rapidB = {id: 'invented-injection-b', age: 287, units: 0.25};
const rapidEnded = {id: 'invented-injection-ended', age: duration, units: 0.75};
const basalA = {id: 'invented-basal-a', age: 16, units: 0.75, insulinId: 'levemir'};
const mealA = {id: 'invented-meal-a', age: 42, carbsG: 13};
const mealB = {id: 'invented-meal-b', age: 93, carbsG: 7};

const cases = [
  ['Q15-LEGACY-FLAT', {slope: 0, rapid: [], food: []}],
  ['Q15-LEGACY-RISE', {slope: 0.013, rapid: [], food: []}],
  ['Q15-LEGACY-FALL', {slope: -0.011, rapid: [], food: []}],
  ['Q15-LEGACY-RAPID', {slope: 0, rapid: [rapidA], food: []}],
  ['Q15-LEGACY-FOOD-EXPLICIT-TAU', {slope: 0, rapid: [], food: [mealA]}],
  ['Q15-LEGACY-COMBINED', {slope: -0.011, rapid: [rapidA, rapidB], food: [mealA, mealB]}],
  ['Q15-LEGACY-BASAL-AND-ENDED', {slope: 0.013, rapid: [rapidEnded], food: [], basal: [basalA]}],
  ['Q15-LEGACY-MEAL-AT-ASOF', {slope: 0, rapid: [], food: [{...mealA, age: 0}]}],
];

for (const [id, scenario] of cases) {
  check(id, () => {
    const actual = forecast.predict(fixture(scenario));
    assert.equal(actual.status, 'EXPERIMENTAL', JSON.stringify(actual));
    assert.equal(actual.modelValidated, false);
    assert.equal(actual.clinicalUse, false);
    assert.equal(actual.uncertainty, 'UNCALIBRATED_HEURISTIC_RANGE');
    assert.equal(actual.forecastAt, instant(0));
    assert.equal(actual.sourceTime, instant(0));
    assert.equal(actual.horizonMinutes, 120);
    assert.equal(actual.stepMinutes, 5);
    assert.equal(actual.points.length, 25);
    assert.deepEqual(actual.snapshot.rinfastInjections, scenario.rapid.filter(item => item.age < duration).map(item => item.id));
    assert.deepEqual(actual.snapshot.mealEvents, scenario.food.map(item => item.id));

    const expectedPeaks = scenario.rapid.filter(item => item.age < peak).map(item => ({
      id: item.id,
      at: instant(peak - item.age),
      inMinutes: peak - item.age,
    }));
    assert.deepEqual(actual.peaks, expectedPeaks);
    let maxAbsErrorMmolPerL = 0;
    const points = [];
    for (const [index, point] of actual.points.entries()) {
      const horizon = index * 5;
      const expected = expectedPoint(horizon, scenario);
      assert.equal(point.horizonMin, horizon);
      assert.equal(point.at, instant(horizon));
      assert.ok([point.glucoseMmol, point.lower, point.upper].every(Number.isFinite));
      assert.ok(point.lower <= point.glucoseMmol && point.glucoseMmol <= point.upper);
      const error = Math.abs(point.glucoseMmol - expected);
      assert.ok(error <= tolerance, `minute ${horizon}: ${point.glucoseMmol} vs ${expected}`);
      maxAbsErrorMmolPerL = Math.max(error, maxAbsErrorMmolPerL);
      points.push({horizonMinutes: horizon, expectedMmolPerL: expected, actualMmolPerL: point.glucoseMmol});
    }
    return {maxAbsErrorMmolPerL, points, expectedPeaks};
  });
}

check('Q15-LEGACY-CONDITIONS-FLAGS-ONLY', () => {
  const scenario = {slope: 0, rapid: [rapidA], food: [mealA]};
  const baselineResult = forecast.predict(fixture(scenario));
  assert.equal(baselineResult.status, 'EXPERIMENTAL');
  for (const condition of ['illness', 'activity']) {
    const flagged = forecast.predict(fixture({...scenario, conditions: {[condition]: true}}));
    assert.equal(flagged.status, 'EXPERIMENTAL');
    assert.deepEqual(flagged.snapshot.flags, [condition + '_unmodeled']);
    for (const [index, point] of flagged.points.entries()) {
      assert.equal(point.glucoseMmol, baselineResult.points[index].glucoseMmol);
      assert.ok(point.lower <= baselineResult.points[index].lower);
      assert.ok(point.upper >= baselineResult.points[index].upper);
    }
  }
  return {expected: 'UNCHANGED_CENTER_WIDER_BAND_WITH_UNMODELED_FLAG', horizons: baselineResult.points.length};
});

console.log(JSON.stringify({
  scope: 'LEGACY_V2_OFFLINE_SYNTHETIC_CHARACTERIZATION',
  nodeVersion: process.version,
  nativeV3: 'NOT_TESTED',
  clinical: 'NOT_VALIDATED',
  toleranceMmolPerL: tolerance,
  total: results.length,
  passed: results.filter(result => result.status === 'PASS').length,
  results,
}, null, 2));
