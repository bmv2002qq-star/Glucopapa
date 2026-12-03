#!/usr/bin/env python3
"""Packaging check for the ordinary application APK, run on the next necessary build.
Do not pass the separate instrumentation APK. This is not a clinical release gate.
"""
import hashlib
import tempfile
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

REFERENCE_SHA256 = "87f07c0df2e6e7a4c17c80cadaa61385b39df5950ec27a2cc90d493c5e557174"
REFERENCE_MARKERS = (
    b"localStorage.setItem(KEY+'_quarantine',raw)",
    b"localStorage.setItem(KEY,JSON.stringify(s))",
    b'id="testControls"',
)

def reference_findings(archive):
    """Catch a renamed exact reference and the known synthetic script fingerprint."""
    findings = []
    for name in archive.namelist():
        if not name.startswith("assets/") or name.endswith("/"):
            continue
        data = archive.read(name)
        if hashlib.sha256(data).hexdigest() == REFERENCE_SHA256:
            findings.append(name + ":Q17_REFERENCE_SHA256")
        elif all(marker in data for marker in REFERENCE_MARKERS):
            findings.append(name + ":Q17_SYNTHETIC_FINGERPRINT")
    return findings

def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.zip"
        with ZipFile(path, "w") as archive:
            archive.writestr("assets/renamed.bin", b"\n".join(REFERENCE_MARKERS))
            archive.writestr("assets/ordinary.html", REFERENCE_MARKERS[0])
            archive.writestr("test-only/source.html", b"\n".join(REFERENCE_MARKERS))
        with ZipFile(path) as archive:
            actual = reference_findings(archive)
        if actual != ["assets/renamed.bin:Q17_SYNTHETIC_FINGERPRINT"]:
            raise RuntimeError("unexpected self-test result: " + repr(actual))
        reference = Path(__file__).resolve().parent / "reference/Q17-GFMealCalc-v0.3.8.html"
        raw = reference.read_bytes()
        if hashlib.sha256(raw).hexdigest() != REFERENCE_SHA256:
            raise RuntimeError("approved reference checksum mismatch")
        with ZipFile(path, "w") as archive:
            archive.writestr("assets/renamed-reference.dat", raw)
        with ZipFile(path) as archive:
            actual = reference_findings(archive)
        if actual != ["assets/renamed-reference.dat:Q17_REFERENCE_SHA256"]:
            raise RuntimeError("reference self-test failed: " + repr(actual))
    print(json.dumps({"status": "PASS", "scenarios": 4}))

def main():
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        return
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
        findings.extend(reference_findings(archive))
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
