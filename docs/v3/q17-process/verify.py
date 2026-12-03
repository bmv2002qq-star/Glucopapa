"""Verify original force-stop artifacts against GitHub digests and expected phase evidence."""
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

root, metadata = Path(sys.argv[1]), Path(sys.argv[2])
info = json.loads(metadata.read_text())
expected_hashes = info["inputSha256"]
results = {}
for artifact in info["artifacts"]:
    api = re.fullmatch(r"q17-process-api-(31|34|35|36)-attempt-\d+", artifact["name"])[1]
    assert api not in results
    path = root / f"api{api}.zip"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == artifact["digest"].removeprefix("sha256:")
    phases = {}
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        prefix = "evidence/" if "evidence/api.txt" in archive.namelist() else ""

        def read(name):
            return archive.read(prefix + name).decode().strip()

        assert read("commit.txt") == info["sha"]
        assert read("api.txt") == api
        assert {file: sha for sha, file in map(str.split, read("input-sha256.txt").splitlines())} == expected_hashes
        for phase in ("pending", "committed"):
            seed = json.loads(read(f"{phase}-state.json"))
            assert seed["mode"] == phase
            assert (seed["record"] is not None) == (phase == "committed")
            match = re.search(rf"VERIFIED phase={phase} before=(\d+) after=(\d+)$", read(f"{phase}-pids.txt"))
            assert match and int(match[1]) == seed["pid"] and match[1] != match[2]
            assert "OK (1 test)" in read(f"{phase}-verify.log").splitlines()
            phases[phase] = {"beforePid": int(match[1]), "afterPid": int(match[2]), "status": "PASS"}
    results[api] = {"artifact": artifact["id"], "sha256": digest, "phases": phases}
print(json.dumps({"run": info["run"], "sha": info["sha"], "api": results}, indent=2))
