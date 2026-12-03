# Q17 — composed native read context: technical evidence

Date: 2026-12-03. Tested commit: `c1b6e3d09c8b8e89adb2fe4585c7be41183ba5f6`.

- [Actions run 47098523733](https://github.com/bmv2002qq-star/Glucopapa/actions/runs/47098523733), job 144225819138: completed/success.
- `:app:assembleDebug :app:assembleDebugAndroidTest`: BUILD SUCCESSFUL.
- Android API 31: `Q17FactLinkInstrumentedTest#q17NativeReadContextPreservesDraftAndAuthorizedJournal`: OK (1 test); passed 1/1. Artifact `q17-read-context-qa-api31`, ID 15714921916.
- APK check: `PASS_KNOWN_MARKERS_ONLY`; not an exhaustive clean-release audit. Overlay reports zero new UI assets and zero new writer grants.
- Native read context source: `GfV3Q17ReadContext.kt`; Q04 draft and Q13 authorized association reads are separate demand-driven calls. No JS registration, treatment calculation, writer or automatic confirmation.

Scope: PASS for this exact staged QA build and targeted scenario only. The ordinary production navigation/UI binding remains OPEN; additional regression and clean-package verification must apply to the final integrated build. No claim of clinical validation, release readiness, or overall Q17 completion. Do not promote this QA evidence to production acceptance or merge main. Preserve the approved HTML, no diagnostic UI or mock treatment data in the application.
