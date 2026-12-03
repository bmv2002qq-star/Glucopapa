#!/usr/bin/env python3
"""Packaging check for the ordinary application APK, run on the next necessary build.
Do not pass the separate instrumentation APK. This is not a clinical release gate.
"""
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

# Exact known test assets/classes, not broad 'diagnostic' or 'research' substring rules:
# several such names are existing runtime dependencies.
FORBIDDEN_ASSETS = (
    "assets/q13-core.js",
    "assets/q11/runtime_readonly_v0121.html",
    "assets/q14/qa-backup-v16.bin",
    "assets/q14/qa-backup-v17.bin",
    "assets/q14/qa-history-blocks.tsv",
    "assets/q14-v05-runtime.html",
    "assets/q16/Q16Arithmetic.cjs",
    "assets/q16/Q16Module.cjs",
    "assets/q16/Q16Observations.cjs",
)
FORBIDDEN_NAMES = (
    "q17-qa-readonly-template.html",
    "q17-gfmealcalc-v0.3.8.html",  # original synthetic reference, not future operational asset
)
FORBIDDEN_DEX = (
    b"Lorg/glukopapa/v3/m00/Q17QaReadOnlyConsumer;",
    b"Lorg/glukopapa/v3/m00/Q17QaTransactionBarrier;",
    b"Lorg/glukopapa/v3/m00/Q17FactLinkInstrumentedTest;",
)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_package.py ordinary-app.apk")
    apk = Path(sys.argv[1])
    with ZipFile(apk) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise SystemExit("duplicate APK entries")
        if "AndroidManifest.xml" not in names or "classes.dex" not in names:
            raise SystemExit("not an ordinary Android application archive")
        findings = [n for n in names if n in FORBIDDEN_ASSETS
                    or Path(n).name.lower() in FORBIDDEN_NAMES
                    or n.endswith((".orig", ".bak"))
                    or n.startswith(("assets/qa-transfer/", "assets/androidTest/"))]
        dex_files = [n for n in names if re.fullmatch(r"classes(?:[0-9]+)?\.dex", n)]
        for dex in dex_files:
            data = archive.read(dex)
            for marker in FORBIDDEN_DEX:
                if marker in data:
                    findings.append(dex + ":" + marker.decode())
        corrupt = archive.testzip()
        if corrupt:
            findings.append("CRC:" + corrupt)
    report = {"apk": apk.name, "entries": len(names), "dexFiles": len(dex_files),
              "knownQaLeakFindings": findings, "status": "FAIL" if findings else "PASS_KNOWN_MARKERS_ONLY"}
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if findings else 0)

if __name__ == "__main__":
    main()
