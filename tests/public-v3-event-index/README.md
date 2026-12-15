# V3 event index proof (Android 16, synthetic only)

This independent test APK uses only an audited subset of the modern V3 v2 schema: profile metadata, the event table, and the existing profile/time index. It is not wired to the legacy main app or to the modern journal UI. It opens the test database read-only and takes a profile and revision from an assumed trusted native caller. The index returns event identity, type, status, UTC time, and revision; it never selects the event payload. Windows include the first instant and exclude the end. A scope too large to prove complete is rejected rather than truncated.

The instrumentation opens and reopens a disposable synthetic file, verifies two in-scope rows, excludes out-of-window, future-revision and foreign-profile rows, and verifies unchanged file bytes. No production database, legacy migration, write grant, clinical calculation, private material, or signed owner app is tested here.
