#!/usr/bin/env bash
set -euo pipefail
mode="$1"; out="$RUNNER_TEMP/v3-event-index"
p=tests/public-v3-event-index
bt="$ANDROID_SDK_ROOT/build-tools/36.0.0"
if [[ "$mode" == build ]]; then
  test ! -e "$out"
  mkdir -m 700 -p "$out"/{classes,dex}
  platform="$ANDROID_SDK_ROOT/platforms/android-36/android.jar"
  javac --release 17 -encoding UTF-8 -cp "$platform" -d "$out/classes" "$p"/*.java
  jar cf "$out/classes.jar" -C "$out/classes" .
  "$bt/d8" --release --min-api 36 --lib "$platform" --output "$out/dex" "$out/classes.jar"
  "$bt/aapt2" link -o "$out/unsigned.apk" -I "$platform" -A "$p/assets" --manifest "$p/AndroidManifest.xml"
  (cd "$out/dex" && zip -q "$out/unsigned.apk" classes*.dex)
  "$bt/zipalign" -f 4 "$out/unsigned.apk" "$out/aligned.apk"
  keydir="$(mktemp -d)"; trap 'rm -rf "$keydir"' EXIT
  export V3_FIXTURE_PASS="$(openssl rand -hex 24)"
  echo "::add-mask::$V3_FIXTURE_PASS"
  keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$keydir/test.p12" -alias fixture \
    -storepass:env V3_FIXTURE_PASS -keypass:env V3_FIXTURE_PASS -keysize 2048 -keyalg RSA \
    -dname 'CN=Disposable V3 Journal Index' -validity 2 >/dev/null 2>&1
  "$bt/apksigner" sign --ks "$keydir/test.p12" --ks-key-alias fixture --ks-pass env:V3_FIXTURE_PASS \
    --out "$out/journal-index.apk" "$out/aligned.apk"
  "$bt/apksigner" verify "$out/journal-index.apk"
elif [[ "$mode" == test ]]; then
  package=org.glukopapa.v3.journalprobe
  serial="$(adb -e get-serialno)"; export ANDROID_SERIAL="$serial"
  [[ "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" == 36 ]]
  [[ "$(adb shell getprop ro.hardware | tr -d '\r')" == ranchu ]]
  [[ -z "$(adb shell pm list packages "$package")" ]]
  adb install -t "$out/journal-index.apk"
  adb shell am instrument -w "$package/org.glukopapa.v3.m00.JournalIndexInstrument" | tr -d '\r' | tee "$out/result.txt"
  grep -Fx 'INSTRUMENTATION_RESULT: v3_index=PASS' "$out/result.txt"
  grep -Fx 'INSTRUMENTATION_CODE: -1' "$out/result.txt"
  printf 'V3 PUBLIC ANDROID16 SCOPED EVENT INDEX PASS %s\n' "$(sha256sum "$out/journal-index.apk" | cut -d' ' -f1)"
else
  exit 2
fi
