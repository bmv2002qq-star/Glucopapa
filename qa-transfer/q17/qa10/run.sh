#!/usr/bin/env bash
set -euo pipefail
adb shell getprop ro.build.version.sdk > evidence/api.txt
git rev-parse HEAD > evidence/commit.txt
classes=$(python3 -c 'import json; print(",".join(json.load(open("qa-transfer/q17/qa10/tests.json"))))')
cd qa-android
gradle --no-daemon :app:connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.class="$classes" \
  2>&1 | tee ../evidence/native.log
