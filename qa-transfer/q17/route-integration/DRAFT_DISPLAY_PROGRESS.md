# Q17 draft display integration — 2026-12-03

- Existing Q04 catalog source: owner-review exact source export (272/272 source hashes checked locally), www/q04/nutrition.html SHA-256 72dfb13418e6af928c596960d050d916fec94628e4d9caad6981ee3dbd71c075. One foodsData block, 1958 unique entries: 1801 grams, 157 millilitres. No duplicate or malformed identifiers or missing display metadata found in that source.
- q17-draft-display.js: 15 targeted V8 assertions passed on initial commit 013ae685b3d208b8fd3d80c3a692869c7982a739. Two boundary checks passed after aligning ID syntax with native Q04 contract (minimum 3 characters, allowed leading punctuation).
- Final JS blob fa9557a2dc64c6ff9f81a61c0030e86512e9dcb3 was reproduced byte-for-byte locally (git hash-object) and verified via Node against all 1958 real catalog references in batches of at most 100. All names, units, bases, identity, order, original portion amount and provenance retained. No numerical treatment output or storage writes. Script verify_draft_display.js is committed; no new catalog copies in APK.
- Native candidate: GfV3Q17CatalogReader.kt streams existing packaged Q04 JSON, caches only static display metadata; GfV3Q17DraftDisplayInput.kt rechecks full native draft after catalog read. Native code not compiled or accepted as of this report.
- prepare_display_input.py stages both classes and one new focused Android instrumentation scenario, without adding UI assets or grants. New workflow commit a230069b11e4bb99731b216e260cf727913b50b8. Await actual CI status; no repeat of previously accepted regressions.
- No working Q17 screen/navigation binding yet; no synthetic HTML in APK; no clinical deployment, no calculated doses, no main merge. Q17 official technical acceptance remains 5/10.

## Evidence update and parallel work, 2026-12-03

- Run [47108541809](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/47108541809), job 144260749587: build successful, Android API 31 focused native display input scenario passed 1/1; known-marker packaging check passed. This supersedes the pending native status above for that exact candidate.
- Commits 6b78ed8d6a60302e29e18cd57fa86f319c3c2da1 and 342f151f369a77adccebd23fda257d8ecd9a3a5c: native envelope boundary validation and retained 12 assertions. Run [47111197664](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/47111197664) first attempt: all 1958 catalog rows and 12 envelope assertions passed; Gradle dependency resolution blocked by HTTP 429 before compilation. Retry job 144276048189 in progress at observation; no new Android result yet.
- Official technical acceptance remains 5/10. Stage-level percentage not yet established by an approved weighted rubric.

## Proposed acceptance inventory for the next read-only UI integration slice

1. Existing Q04 navigation reaches the intended Q17 route; no diagnostic or duplicate screen.
2. Native draft envelope is read on entry and refresh, using the existing profile/restore/revision context; stale or failed reads clear displayed facts and do not permit actions.
3. Actual catalog identity, amount, units and manual totals appear in approved plate layout; missing reference or quantity remains unknown, not zero; empty plate is explicit.
4. No demonstration chart, test timer, synthetic event, localStorage persistence, invented glucose value or clinical calculation is shipped. Unconnected data and actions remain unavailable.
5. Q17 performs no new writes, creates no duplicate events or meals, adds no writer grants; history coverage remains NOT_PROVEN.
6. Android instrumentation verifies actual route, reload and failure behavior, not just detached input; package checks and final regressions remain separate gates.

These six checks are a proposed slice-level acceptance inventory, not a replacement for the existing official ten-stage plan or an assertion of six completed tests. Preserve approved layout and source reference; do not merge to main or claim clinical readiness.

## Native-to-WebView QA checkpoint

- Retry 47111197664 / job 144276048189 completed successfully, including ordinary APK and test APK build, focused emulator test and known-marker package check; applies to the tested commit, not all Q17.
- Added prepare_plate_webview.py (84b71192985a2ae598f86f7f8f72d7a2005b3611) and dedicated workflow (e0e3352f7bd2b7ed68be71f8e25db15f5447bc44). Test reads actual native Q04 draft envelope, loads two packaged scripts in an isolated Android WebView, checks the millilitre quantity, unresolved references, text-only rendering, rejection/clearing on invalid permission flags, and unchanged revision/event counts. The test HTML exists in instrumentation only; no route registration, no new grants or treatment calculations. Run 47118806492 observed IN_PROGRESS, no PASS claimed.
- Proposed stage 7 technical working rubric (equal evidence gates, separate from official module score): Q04 handoff, authorized Q13 read, composed context, native catalog metadata, envelope validation = five evidenced gates; native-to-WebView rendering and actual production route/context binding remain open. 5/7 = 71.4% by this working rubric only; official Q17 score remains 5/10. Stage 8 full UI/Android matrix remains distinct.
- Independent next task: inspect restored exact MainActivity/GfV3Bridge and existing Q04 navigation, identify safe route-scoped transport and lifecycle hooks before production binding. Preserve approved design, prevent stale presentation, no global new JS writer, no synthetic screen in application. No accepted shared baseline issued for Q18–Q22.


## Actual plate route checkpoint
- Independently downloaded run 47118806492 artifact 15729330366. Archive SHA-256 d60133bed0e27e02116d4144535dc5a99f05d45aa2711983d33deadb3e42af2b equals GitHub digest; ZIP CRC OK, commit e0e3352f7bd2b7ed68be71f8e25db15f5447bc44, exact instrumentation ID q17NativeDraftRendersInRealWebViewWithoutWrites, OK (1 test), terminal code -1. Package known-marker check PASS; 1958 catalog rows and 12 envelope assertions PASS. Stage 7 working rubric 6/7 = 85.7%; formal Q17 remains 5/10.
- Candidate f2bd437b8ee2173d8beb17070d04cb22ae411b77 and workflow 5f6395169ec36d273f4588aad0a75b6909903835: actual Q04 plate link opens non-exported GfV3Q17PlateActivity with isolated origin, native push only, no JS bridge, no new grants, read-only plate and manual declared totals, no calculated doses, no synthetic reference scripts. Existing Q04 calculation action is not repurposed. This is a restricted plate slice, NOT the whole approved interface.
- Independently checked 272/272 hashes from owner-review exact source; three exact source anchors unique; Q04 catalog JSON remains byte-identical across navigation insertion (1958 rows, SHA-256 9cb95b2431f5c29ff0375dd531ba254424f4720e44d8f1fcb042c1940939700a). Reference HTML SHA confirmed; 9380 bytes of CSS without remote URLs, imports or scripts. CI source restoration/overlay step completed on actual run 47120525730; build in progress at observation.
- Outstanding audit items: currently catalog reader is reconstructed each poll (performance optimization: cache only immutable catalog metadata per Activity, never profile/draft); snapshot delivery has a bounded stale window (2s poll, 6s display expiration) and is not suitable for treatment decisions; verify invalidation/restore, pause/resume and denied external navigation in actual route; complete approved UI stages and four-API regressions separately. Do not equate passing single API route with full module readiness. No merge to main, no accepted shared Q17 baseline issued.
