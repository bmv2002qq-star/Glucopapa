"""Verify original reported API, source hashes and exact test IDs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

root, evidence = map(Path,sys.argv[1:])
plan = json.loads((root/"qa-transfer/q17/owner-review/tests.json").read_text())
expected = {(cls,test) for cls,tests in plan.items() for test in tests}
info = json.loads((evidence/"metadata.json").read_text())
results = {}
for record in info["artifacts"]:
    api = re.fullmatch(r"q07-owner-review-api-(31|34|35|36)-attempt-\d+",record["name"])[1]
    archive_path = evidence/f"api{api}.zip"
    if not archive_path.is_file(): continue
    assert api not in results
    digest = sha256(archive_path.read_bytes()).hexdigest()
    assert digest == record["digest"].removeprefix("sha256:")
    with ZipFile(archive_path) as z:
        assert z.testzip() is None
        assert z.read("evidence/commit.txt").decode().strip() == info["head_sha"]
        assert z.read("evidence/api.txt").decode().strip() == api
        for line in z.read("evidence/input-sha256.txt").decode().splitlines():
            h,p = line.split()
            assert sha256((root/p).read_bytes()).hexdigest() == h
        statuses = {}
        for file in z.namelist():
            if not Path(file).name.startswith("TEST-") or not file.endswith(".xml"): continue
            for case in ET.fromstring(z.read(file)).iter("testcase"):
                key = case.attrib["classname"], case.attrib["name"]
                assert key not in statuses, key
                statuses[key] = "FAIL" if any(case.find(tag) is not None for tag in ("error","failure")) else (
                    "SKIP" if case.find("skipped") is not None else "PASS")
        selected = expected
        if api == "31" and info.get("focusedApi31"):
            selected = {("org.glukopapa.v3.m00.Q07OwnerReviewInstrumentedTest",
                         "actualActivityOffersNativeReviewWithoutSendingAnotherAction")}
        assert selected == statuses.keys()
        results[api] = {"artifact":record["id"], "sha256":digest, "tests":{f"{a}#{b}":statuses[a,b] for a,b in sorted(statuses)}}
print(json.dumps({"sha":info["head_sha"],"run":info["id"],"api":results},indent=2))
