# Q17 v0.3.8 — inventory of accepted UI source

Original recovered from the user's library (version 1): Q17-GFMealCalc-v0.3.8.html.
Exact original bytes: 50766.
SHA-256: 87f07c0df2e6e7a4c17c80cadaa61385b39df5950ec27a2cc90d493c5e557174.
One inline script, no external script/link/iframe references. Static inspection of the exact original (not an Android run).

## Integration seams

| DOM IDs | Present behavior | Disposition |
| --- | --- | --- |
| confirmPlate | Copies synthetic foods, constructs synthetic profile/revision snapshot | Keep visual controls; separate unverified draft from actual data |
| confirmInjection, commitShot, cancelShot | Local pending object and simulated event | Do not treat as native receipt or real injection |
| skipInjection | Synthetic no-new-shot branch | Keep distinct from missing or unknown evidence |
| startMeal, ateAll, saveActual, finishMeal | Mutate local fixture state, simulated events | Preserve visual stages; do not treat them as GFStorage facts |
| showCorrection, saveCorrection | Fixture correction | Keep corrections distinct from original fact |
| rebind, revision, reset, newTest | Synthetic context and reset controls | Test-only, must not be bound to real profile or storage |
| advance1, advance5, stopTimer | Synthetic seconds/timer | Test-only; never interpret as a medical timing recommendation |

The script has three localStorage references (load, quarantine, save), one Math.random fallback, one setInterval and no GPV3 native bridge, fetch or XMLHttpRequest. Local simulation is not a source of truth. Do not put the unchanged mockup on the operational route or expose raw writer APIs to it. Preserve accepted layout, CSS and controls while separating synthetic behavior from any future native integration. No medical computation, live-data activation, or publication in this QA scope.

## Evidence and status
Original source hash verified locally. This inventory is an audit artifact, not an implemented route. The exact UI file has been recovered, and the accepted ordinary Android tree is reconstructible (CI run 47094250542). No new Android tests or Gradle build were performed in this inventory cycle. The accepted application readiness remains 5/10 until the remaining acceptance gates are demonstrated.
