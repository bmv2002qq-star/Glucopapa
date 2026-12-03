#!/usr/bin/env bash
set -euo pipefail
app=org.glukopapa.v3.m00.q06qa
test_runner="$app.test/androidx.test.runner.AndroidJUnitRunner"
klass=org.glukopapa.v3.m00.Q17ProcessRecoveryTest
[[ "$(adb get-serialno)" == emulator-* ]]
[[ "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
adb shell getprop ro.build.version.sdk > evidence/api.txt
adb install qa-android/app/build/outputs/apk/debug/app-debug.apk
adb install qa-android/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
for phase in pending committed; do
  adb shell pm clear "$app" | grep -Fx Success
  adb logcat -c
  adb shell am instrument -w -e qaPhase "$phase" -e class "$klass#seedAndWaitForForcedStop" "$test_runner" > "evidence/$phase-seed.log" 2>&1 &
  seed=$!
  before=
  for ((i=0;i<100;i++)); do
    if snapshot=$(adb shell run-as "$app" cat no_backup/q17-process-test/state.json 2>/dev/null); then
      before=$(jq -er .pid <<< "$snapshot")
      printf '%s\n' "$snapshot" > "evidence/$phase-state.json"
      break
    fi
    kill -0 "$seed"
    sleep 0.25
  done
  [[ "$before" =~ ^[0-9]+$ ]]
  adb shell pidof "$app" | tr -d '\r' | grep -Fx "$before"
  adb shell am force-stop "$app"
  [[ -z "$(adb shell pidof "$app" || true)" ]]
  wait "$seed" || true
  adb shell am instrument -w -e qaPhase "$phase" -e class "$klass#verifyInReplacementProcess" "$test_runner" | tr -d '\r' | tee "evidence/$phase-verify.log"
  grep -Fx 'OK (1 test)' "evidence/$phase-verify.log"
  adb logcat -d -s Q17ProcessQA:I | grep -E "VERIFIED phase=$phase before=$before after=[0-9]+" | tee "evidence/$phase-pids.txt"
done
