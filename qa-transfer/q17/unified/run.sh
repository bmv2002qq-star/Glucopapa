#!/usr/bin/env bash
set -euo pipefail
adb shell getprop ro.build.version.sdk > evidence/api.txt
selector=$(cat evidence/selector.txt)
cd qa-android
gradle --no-daemon :app:connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.class="$selector" 2>&1 | tee ../evidence/native.log
