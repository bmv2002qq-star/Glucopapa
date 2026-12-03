set -euo pipefail
[[ "$(adb get-serialno)" == emulator-* ]]
[[ "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
mkdir -p evidence
(cd packages; sha256sum -c SHA256SUMS)
cp packages/SHA256SUMS evidence/apk-sha256.txt
[[ "$(cat packages/commit.txt)" == 3388d95bac0c120752de66811b33c589cb992a20 ]]
cp packages/commit.txt evidence/built-commit.txt
cp packages/runner/tests.json evidence/tests.json
adb shell getprop ro.build.version.sdk | tr -d '\r' > evidence/api.txt
selector=$(python3 -c 'import json; d=json.load(open("packages/runner/tests.json")); print(",".join(c+"#"+m for c,ms in d.items() for m in ms))')
adb install packages/app.apk
adb install packages/test.apk
adb shell am instrument -w -r -e class "$selector" org.glukopapa.v3.m00.q06qa.test/androidx.test.runner.AndroidJUnitRunner | tr -d '\r' | tee evidence/ordinary.log
python3 packages/runner/verify_instrument.py evidence/ordinary.log ordinary | tee evidence/ordinary-verified.json
