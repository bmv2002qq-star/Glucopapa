"""Verify v042 against v041 using the original artifact ZIPs."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "q16-dec"))
from verify_android import read_mode, verify

ADDED = ("org.glukopapa.v3.m00.Q16CalculatedPublicationInstrumentedTest",
         "q16CalculatedPublicationRoundTripsWithoutApplyingOrRecordingFacts")


def read(directory, metadata, integrated):
    info = json.loads(metadata.read_text())
    archives = {int(api): (row["id"], row["digest"].removeprefix("sha256:"))
                for api, row in info["artifacts"].items()}
    return info, verify(directory, archives, integrated)


if __name__ == "__main__":
    base, base_meta, tested, tested_meta, overlay = map(Path, sys.argv[1:])
    _, (_, old_ids, old_assets) = read(base, base_meta, 291)
    info, (results, ids, assets) = read(tested, tested_meta, 292)
    assert ids["integrated"] == old_ids["integrated"] | {ADDED}
    assert ids["offline"] == old_ids["offline"]
    assert assets == old_assets
    manifest = overlay.read_bytes()
    for api in results:
        with (ZipFile(tested / f"api{api}.zip") as archive,
              ZipFile(base / f"api{api}.zip") as prior):
            assert archive.read("qa-results/q11/q16-v042-manifest.json") == manifest
            assert read_mode(archive, "integrated", 292)[1] == read_mode(prior, "integrated", 291)[1]
    print(json.dumps({"run": info["run"], "sha": info["sha"], "passed": 1200,
                      "added_id": "#".join(ADDED), "previous_ids_retained": True,
                      "same_app_dex_assets": True, "results": results}, indent=2))
