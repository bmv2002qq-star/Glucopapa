# Q16 v0.1.7 — disposable synthetic arithmetic witness

This folder is intentionally outside Android application sources. Not a production module, not a therapy calculator, not an authorisation boundary. No real patient data, no dosage recommendation, no coefficient proposals, no setting writes, no schedule, no WebView bridge. The QA scope and receipt flags are test assertions only. A caller could spoof these flags: never connect this test harness to a live profile. The output is descriptive arithmetic or UNKNOWN, including `proposal:null`, `activeValue:null`, and all activation flags false.

Run from this folder with Node 22 and Python 3:

```
node test_core.js
python independent_crosscheck.py
```

The first command executes 147 named test cases. The second generates 128 deterministic synthetic cases and checks the JS results against independent Python Fraction arithmetic. It is not a clinical test. For the 03:00 day, the test adapter validates supplied calendar endpoints and uses the unchanged GFTimeGrid V3 v0.2.0 donor for slots. The donor bytes were independently compared to the integrated API31 APK from Q14 v043 run 46319678660. Exact rational outputs avoid choosing an unapproved rounding policy. Integers in milli-units, canonical millisecond UTC, QA profile/ID restrictions and 10,000-row bound are test transport constraints only, not clinical or production rules.

Day TDD requires a completed synthetic injection ledger; meal coverage is independent. Daily observed meal ratio requires both ledgers and explicit split of mixed injections. For slot arithmetic, only explicit mutually linked one-to-one same-slot pairs are demonstrated. No rule for ambiguous or cross-slot pairs is asserted. No zero substituted for missing slots. Correction equation evaluates preselected synthetic endpoints only, not event eligibility (IOB/COB, stable CGM, intervals, illness, activity or hypo criteria are not decided). No 3–4/7-day statistical method or event-count threshold is invented. No automatic application or publication.

Production work remains open: prove completeness and lineage of actual facts, native snapshot/permissions/session fence, agreed purpose and linkage, approved selection/aggregation policy, exact historical COB and IOB, Q01 proposals separated from effective values, Android scheduling and tests. See project journal and PORT_GAPS.md.
