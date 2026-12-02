# Q16 v043 — correction of date boundary and descriptive aggregation
Verified source/test commit 3d576165bb5aa7e105b77ec702e407b08b154ddf. Owner scope unchanged.
- Fixed an observation-layer defect: equal six-hour slot IDs could incorrectly admit a meal and injection from different dates. The candidate now checks local calendar date, slot and 03:00 profile-day boundary. Cross-boundary pairs remain unassigned pending policy, rather than silently attributed.
- Added descriptive results for eight independent kind/slot groups: number of observed episodes and profile days, median of observations and median of day medians. Neither statistic is selected as a coefficient. Counts do not establish coverage or physiological independence.
- Replayed the exact committed source and tests in an isolated JS harness: arithmetic 48/48, observations 41/41, total 89/89. No Node CLI or Android execution. No new large synthetic study.
- Remaining real gate: select and approve eligibility/aggregation rules in M01–M05/M07; GFStorage evidence adapter and authorized scoped CALCULATED path; local/integration/Android acceptance. Historical estimates deliberately remain null. No clinical or active-setting application.
- Working APK, GFStorage and neighboring modules unchanged. NHS deferred. Q16 OPEN; Q17 NOT_STARTED.
