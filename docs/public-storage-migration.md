# V3 storage migration: restore fence

This ports the process-local guard that invalidates stale data requests after a restore attempt. It does not read or write a database and is not connected to the public legacy journal yet. The modern and legacy schemas are distinct. Do not use the guard alone as proof of data migration.

The standalone synthetic test was compiled with Kotlin/JVM 2.0.21 (target Java 17). It verifies capture, stale rejection for actions and restores, invalidation, observer failure isolation and unsubscribe. Android WebView and APK update retention are separate unverified checks.
