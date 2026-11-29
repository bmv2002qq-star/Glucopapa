'use strict';
const assert = require('node:assert/strict');
const test = require('node:test');
const legacy = require('../../../android-mvp3/app/src/main/assets/www/modules/GFCoefficients_v0.1.2/src/gfcoefficients.js');
const grid = require('../../../qa/v3-q01/overlay/android-app/app/src/main/assets/www/q01/GFTimeGridV3_v0.2.0.js');

const start = '2026-11-21T00:00:00Z';
const end = '2026-11-28T00:00:00Z';
const empty = () => ({
  schemaVersion: 5, revision: 7, profile: { timeZone: 'UTC' },
  cgm: [], events: [], mealSessions: [], coverage: null,
});
const run = (snapshot, options = {}) =>
  legacy.analyze({ snapshot, asOfIso: end, ...options });
const range = [
  ['00:00','00-06'], ['05:59','00-06'], ['06:00','06-12'],
  ['11:59','06-12'], ['12:00','12-18'], ['17:59','12-18'],
  ['18:00','18-00'], ['23:59','18-00'],
];
for (const [clock, id] of range) {
  test('Q16-GRID-' + clock + ' maps to ' + id, () => {
    assert.equal(grid.slotForInstant('2026-11-28T' + clock + ':00+03:00', 'Europe/Minsk').id, id);
  });
}

test('Q16-GRID-DST uses the profile time zone for both occurrences of a repeated hour', () => {
  assert.equal(grid.slotForInstant('2026-10-25T00:30:00Z', 'Europe/Berlin').id, '00-06');
  assert.equal(grid.slotForInstant('2026-10-25T01:30:00Z', 'Europe/Berlin').id, '00-06');
  assert.equal(grid.slotForInstant('2026-03-29T03:59:00Z', 'Europe/Berlin').id, '00-06');
  assert.equal(grid.slotForInstant('2026-03-29T04:00:00Z', 'Europe/Berlin').id, '06-12');
});

test('Q16-GRID-midnight uses the date rollover in the selected profile', () => {
  assert.equal(grid.slotForInstant('2026-11-27T20:59:00Z', 'Europe/Minsk').id, '18-00');
  assert.equal(grid.slotForInstant('2026-11-27T21:00:00Z', 'Europe/Minsk').id, '00-06');
  assert.throws(() => grid.slotForInstant('2026-11-28T00:00:00', 'Europe/Minsk'), { code: 'TIME_INSTANT_REQUIRED' });
});

test('Q16-A11-01 donor uses three legacy intervals; V3 requires explicit review', () => {
  assert.deepEqual(legacy.PERIODS.map(s => [s.from,s.to]), [[6,11],[11,17],[17,6]]);
  const row = { id: 'synthetic', kind: 'carb_g_per_u', windowLocal: { from: '06:00',to: '11:00' } };
  assert.deepEqual(grid.auditLegacy([row]), {
    warnings: [{ id:'synthetic',kind:'carb_g_per_u',issue:'LEGACY_WINDOW_REQUIRES_MANUAL_REVIEW' }],
    rewritten: 0, hasLegacy: true,
  });
});

test('Q16-A11-02 donor rejects schema15 and requires the legacy research port', () => {
  assert.throws(() => run({ ...empty(), schemaVersion: 15 }), /schemaVersion 1–5/);
  assert.throws(() => legacy.createService({ researchPort: {} }), /role=research/);
});

test('Q16-A11-03 donor flags research-only and makes no proposal or setting change', () => {
  const fixture = empty();
  const before = structuredClone(fixture);
  for (const windowDays of [3,4,7]) {
    const result = run(fixture, { windowDays });
    assert.deepEqual(result.statuses, { medicalUse:false,coefficientProposalCreated:false,automaticallyApplied:false });
    assert.equal(result.days.length, windowDays);
    assert.equal(result.statistics.fullyDeclaredDays, 0);
    assert.equal(result.statistics.medianRecordedTddU, null);
    assert.equal(result.mealPeriods.every(p => p.medianObservedGramsPerUnit === null), true);
    assert.equal(result.correctionObservations.length, 0);
    assert.ok(Object.isFrozen(result.statistics));
    assert.deepEqual(run(fixture, { windowDays }), result);
  }
  assert.deepEqual(fixture, before);
});

function mealAndInjection() {
  const snapshot = empty();
  snapshot.mealSessions = [{
    id:'meal',status:'completed',startedAt:'2026-11-27T12:00:00Z',
    actualPlate:{totals:{carbs:24}},
  }];
  snapshot.events = [{
    id:'injection',type:'insulin_injection',status:'confirmed',insulinId:'rinfast',
    units:2,administeredAt:'2026-11-27T11:55:00Z',
  }];
  return snapshot;
}

test('Q16-LEGACY synthetic meal arithmetic agrees with an independent quotient', () => {
  const result = run(mealAndInjection());
  assert.equal(result.mealObservations.length, 1);
  assert.equal(result.mealObservations[0].observedGramsPerUnit, 24/2);
  assert.equal(result.mealObservations[0].clinicalValidation, false);
  assert.equal(result.statuses.coefficientProposalCreated, false);
});

test('Q16-SCOPE-01 legacy donor relies on its caller to scope meal and injection', () => {
  const snapshot = mealAndInjection();
  snapshot.profile.profileId = 'qa-profile-a';
  snapshot.mealSessions[0].profileId = 'qa-profile-a';
  snapshot.events[0].profileId = 'qa-profile-b';
  assert.equal(run(snapshot).mealObservations.length, 1);
});

test('Q16-REVISION-01 legacy service does not bind the returned snapshot to a current revision', () => {
  const snapshot = mealAndInjection();
  const service = legacy.createService({
    researchPort: { getSnapshot: () => snapshot, getRevision: () => snapshot.revision + 1 },
  });
  assert.equal(service.sourceRevision(), 8);
  const result = service.run({ asOfIso: end });
  assert.equal(result.sourceRevision, 7);
  assert.equal(result.mealObservations.length, 1);
});

test('Q16-LEGACY correction observation can consume a CGM reading after as-of', () => {
  const snapshot = empty();
  const injection = Date.parse('2026-11-27T21:00:00Z');
  snapshot.events.push({ id:'correction',type:'insulin_injection', status:'confirmed',
    insulinId:'rinfast',units:2,administeredAt:new Date(injection).toISOString() });
  for(let offset = 0; offset <= 170; offset += 10)
    snapshot.cgm.push({ts:injection+60_000*offset,mmol:8,kind:'observed'});
  const options = { correctionTags: [{injectionId:'correction',intent:'correction_only',userVerified:true}] };
  assert.equal(run(snapshot, options).correctionObservations[0].observedChangePerUnit, 0);
  snapshot.cgm.push({ts:Date.parse(end)+5*60_000,mmol:4,kind:'observed'});
  const result = run(snapshot, options);
  assert.equal(result.statistics.cgmReadings, 18);
  assert.equal(result.correctionObservations[0].observedChangePerUnit, (8-4)/2);
  assert.equal(result.statuses.coefficientProposalCreated, false);
});

test('Q16-LEGACY complete local calendar days can have 23 or 25 hours', () => {
  const midnight = day => legacy.localStartUtc(day,'Europe/Berlin');
  assert.equal((midnight('2026-03-30')-midnight('2026-03-29'))/3600000, 23);
  assert.equal((midnight('2026-10-26')-midnight('2026-10-25'))/3600000, 25);
  const result = run({...empty(),coverage:{startIso:start,endIso:end,declaredBy:'parent',confirmedComplete:true}});
  assert.equal(result.statistics.fullyDeclaredDays, 7);
});
