"""Apply the owner review overlay to the pinned QA-12/13 source snapshot."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
root = Path("qa-android")
plan = json.loads((here / "tests.json").read_text())
expected = {(cls, test) for cls, tests in plan.items() for test in tests}
action, api = sys.argv[1:]
if api == "31":
    expected = {("org.glukopapa.v3.m00.Q07OwnerReviewInstrumentedTest",
                 "actualActivityOffersNativeReviewWithoutSendingAnotherAction")}
if action == "prepare":
    subprocess.run([sys.executable, str(here.parent / "qa12-13/check.py"), "31", "prepare"],
                   check=True, stdout=subprocess.DEVNULL)
    manifest = json.loads((here / "overlay.json").read_text())
    patch = here / "candidate.patch"
    assert sha256(patch.read_bytes()).hexdigest() == manifest["patchSha256"]
    subprocess.run(["patch","-p1","--batch","--fuzz=0","-i",str(patch)],cwd=root,check=True,stdout=sys.stderr)
    baseline = json.loads((here.parent / "qa12-13/source.json").read_text())
    wanted = baseline | manifest["files"]
    assert wanted == {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
                      for p in root.rglob("*") if p.is_file()}
    print(",".join(f"{cls}#{test}" for cls,test in sorted(expected)))
elif action == "verify":
    all_ids = []
    for file in (root / "app/build/outputs/androidTest-results").rglob("TEST-*.xml"):
        for entry in ET.parse(file).iter("testcase"):
            assert not any(entry.find(tag) is not None for tag in ("failure","error","skipped"))
            all_ids.append((entry.get("classname"),entry.get("name")))
    assert len(all_ids) == len(set(all_ids)) == len(expected) and set(all_ids) == expected
    print(json.dumps({"passed": len(all_ids), "tests": sorted(f"{a}#{b}" for a,b in all_ids)},indent=2))
else:
    raise SystemExit("Unsupported action")
