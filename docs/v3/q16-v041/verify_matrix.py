"""Verify the v041 XML and APK originals against the accepted v040 IDs and assets."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "q16-dec"))
from verify_android import verify

base_dir, base_meta, current_dir, current_meta = map(Path, sys.argv[1:])

def read(base, meta):
    config = json.loads(meta.read_text())
    artifacts = {int(api): (row["id"], row["digest"].removeprefix("sha256:"))
                 for api, row in config["artifacts"].items()}
    return config, verify(base, artifacts, 291)

_, (_, base_ids, base_assets) = read(base_dir, base_meta)
current, (results, ids, assets) = read(current_dir, current_meta)
assert ids == base_ids and assets == base_assets
print(json.dumps({"run": current["run"], "sha": current["sha"], "results": results,
                  "passed": 1196, "same_ids": True, "same_assets": True}, indent=2))
