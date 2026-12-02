#!/usr/bin/env bash
set -euo pipefail
adb shell getprop ro.build.version.sdk > evidence/api.txt
git rev-parse HEAD > evidence/commit.txt
cd qa-android
gradle --no-daemon :app:connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.class=org.glukopapa.v3.m00.Q17ReceiptReadbackInstrumentedTest \
  2>&1 | tee ../evidence/native.log
