"""Verify original Android ZIPs and reconcile every selected test with raw XML."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

root, transfer, metadata = map(Path, sys.argv[1:])
sha = lambda data: sha256(data).hexdigest()
plan = json.loads((transfer / "tests.json").read_text())
run = json.loads(metadata.read_text())
inputs = {n: sha((transfer / n).read_bytes()) for n in ("candidate.zip", "source.json", "tests.json")}
rows = {}
for api in ("31", "34", "35", "36"):
    selection = plan["31" if api == "31" else "matrix"]
    expected = {f"{owner}#{test}" for owner, tests in selection.items() for test in tests}
    observed, proof, xml_hashes = {}, {}, {}
    bundle = root / f"api{api}.zip"
    if bundle.is_file():
        record = next(x for x in run["artifacts"] if f"-api-{api}-" in x["name"])
        assert sha(bundle.read_bytes()) == record["digest"].removeprefix("sha256:"), bundle
        with ZipFile(bundle) as z:
            assert z.testzip() is None, bundle
            assert z.read("evidence/commit.txt").decode().strip() == run["head_sha"]
            pinned = {Path(name).name: digest for digest, name in
                      (line.split() for line in z.read("evidence/input-sha256.txt").decode().splitlines())}
            assert pinned == inputs
            proof = {"sha256": record["digest"], "id": record["id"]}
            names = set(z.namelist())
            for n in ("evidence/assemble.log", "evidence/native.log"):
                proof[Path(n).name] = (
                    "SUCCESSFUL" if n in names and "BUILD SUCCESSFUL" in z.read(n).decode(errors="replace")
                    else "FAILED_OR_MISSING")
            tests = sorted(n for n in names if Path(n).name.startswith("TEST-") and n.endswith(".xml"))
            if tests:
                assert z.read("evidence/api.txt").decode().strip() == api
            for name in tests:
                data = z.read(name)
                xml_hashes[name] = sha(data)
                for case in ET.fromstring(data).iter("testcase"):
                    key = f"{case.get('classname')}#{case.get('name')}"
                    assert key not in observed, (api, key)
                    observed[key] = ("FAIL" if any(case.find(t) is not None for t in ("failure", "error"))
                                     else "SKIP" if case.find("skipped") is not None else "PASS")
    rows[api] = {"expected": len(expected), "passed": sum(observed.get(k) == "PASS" for k in expected),
                 "unexpected": sorted(observed.keys() - expected), "artifact": proof,
                 "xmlSha256": xml_hashes, "tests": {k: observed.get(k, "NOT_RUN") for k in sorted(expected)}}
print(json.dumps({"commit": run["head_sha"], "run": run["id"], "inputSha256": inputs, "api": rows}, indent=2))
