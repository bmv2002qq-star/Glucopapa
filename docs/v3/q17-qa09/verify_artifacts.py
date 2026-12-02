"""Verify original QA09 CI archives, not a rerun."""
from hashlib import sha256
import json
from pathlib import Path
import ast
import sys
from zipfile import ZipFile
from xml.etree import ElementTree as ET

directory, metadata = map(Path, sys.argv[1:])
info = json.loads(metadata.read_bytes())
contract = Path(__file__).resolve().parents[3] / "qa-transfer/q17/qa09/verify.py"
expected = {}
for node in ast.parse(contract.read_text()).body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        name = node.targets[0].id
        if name in ("TEST_CLASS", "EXPECTED"):
            expected[name] = ast.literal_eval(node.value)
results = {}
for api, artifact in info["artifacts"].items():
    source = directory / f"api{api}.zip"
    digest = sha256(source.read_bytes()).hexdigest()
    assert digest == artifact["digest"].removeprefix("sha256:")
    with ZipFile(source) as z:
        assert z.testzip() is None
        assert z.read("evidence/commit.txt").decode().strip() == info["sha"]
        assert z.read("evidence/api.txt").decode().strip() == api
        assert "PASS 231/231" in z.read("evidence/prepare.txt").decode()
        assert info["test_sha256"] in z.read("evidence/prepare.txt").decode()
        names = [n for n in z.namelist() if "/TEST-" in n and n.endswith(".xml")]
        assert len(names) == 1, names
        xml = z.read(names[0])
        root = ET.fromstring(xml)
        cases = list(root.iter("testcase"))
        assert len(cases) == len(expected["EXPECTED"])
        assert {c.get("name") for c in cases} == expected["EXPECTED"]
        assert all(c.get("classname") == expected["TEST_CLASS"] for c in cases)
        assert not any(list(root.iter(tag)) for tag in ("failure", "error", "skipped"))
        gate = json.loads(z.read("evidence/verified.json"))
        assert gate["passed"] == 6 and set(gate["ids"]) == expected["EXPECTED"]
        results[api] = {"artifact": artifact["id"], "zip_sha256": digest,
                        "xml_sha256": sha256(xml).hexdigest(), "passed": 6,
                        "crc": "PASS", "tests": gate["ids"]}
print(json.dumps({"sha": info["sha"], "run": info["run"], "source_sha256": info["source_sha256"],
                  "test_sha256": info["test_sha256"], "results": results,
                  "passed": sum(row["passed"] for row in results.values())}, indent=2))
