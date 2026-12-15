# Public migration, first unit

Only source and synthetic verification code have been ported in this unit. This is not an app release. The new Action uses a standard public Linux runner and checks boot of a fresh API 36 emulator. It does not install an app, sign an APK, upload artifacts, access private sources, or reuse prior installed-app results.

The journal host origin rule is a standalone module tested with synthetic Window objects. The production V3 WebView does not load this module yet. Real WebView and update retention remain separate tests.
