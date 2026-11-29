"""Check existing Q14 artifacts without running tests or installing APKs."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ARTIFACTS = {
    31: (15324142189, "c70ccae19bd610c9f7b7bda24fefaaa45936202ae4393bfe785a53c42c5882a0"),
    34: (15324209034, "65d56dbf6def9bb7ec7b52d92e1bd06f8e9d7e233d25b47810a4527da2cd6d90"),
    35: (15324189155, "aa6010fae41081551dcf016a1e5c62cdbe1aaef6eef8e1f464ac1d977dc3f1c0"),
    36: (15325410620, "2384f4bfddab3508e142a129879625789f4e93dd76c4a991cceaaf5664ac4853"),
}
SCREENS = {
    "assets/www/q11/chart.html": "ada6f287e773626b8a84a7e5f624fe063220ae4e92dc3a88fd784dc1f03d07dc",
    "assets/www/q14/meal-absorption.html": "416882c56fe4ac77b9b6bbffb7829f3f3e8bcfc70f52451d3c037d759896af2a",
}
MODES = {"integrated": 263, "offline": 8}
PREFIX = "qa-results/v042"
FOLLOWUP_CASE = ("org.glukopapa.v3.m00.Q14LeaseClockInstrumentedTest",
                 "q14ObservedWallClockRollbackInvalidatesCurrentWitness")


def digest(data):
    return sha256(data).hexdigest()


def verify_mode(archive, mode, count, previous):
    names = [name for name in archive.namelist()
             if name.startswith(f"{PREFIX}/{mode}/outputs/androidTest-results/") and name.endswith(".xml")]
    assert len(names) == 1, names
    root = ElementTree.fromstring(archive.read(names[0]))
    cases = list(root.iter("testcase"))
    ids = {(case.attrib["classname"], case.attrib["name"]) for case in cases}
    assert len(cases) == len(ids) == int(root.attrib["tests"]) == count
    for kind in ("failure", "error", "skipped"):
        assert not list(root.iter(kind)), (mode, kind)
    assert previous.setdefault(mode, ids) == ids, mode
    apk_path = f"{PREFIX}/{mode}/outputs/apk/debug/app-debug.apk"
    apk_bytes = archive.read(apk_path)
    with ZipFile(BytesIO(apk_bytes)) as apk:
        files = {name: digest(apk.read(name)) for name in apk.namelist()
                 if not name.endswith("/") and (name.startswith("assets/") or
                    (name.startswith("classes") and name.endswith(".dex")))}
        for name, expected in SCREENS.items():
            assert files[name] == expected, name
    return files, digest(apk_bytes)


def verify_archives(directory, artifacts, modes):
    previous = {}
    apis = {}
    results = {}
    for api, (artifact, expected) in artifacts.items():
        path = directory / f"api{api}.zip"
        assert digest(path.read_bytes()) == expected, path.name
        with ZipFile(path) as archive:
            assert archive.testzip() is None, path.name
            results_by_mode = {mode: verify_mode(archive, mode, count, previous)
                               for mode, count in modes.items()}
            files = results_by_mode["integrated"][0]
            assert files == results_by_mode["offline"][0]
            assert len(files) == 60
            exits = json.loads(archive.read(f"{PREFIX}/exit.json"))
            assert exits == {"integrated_exit": 0, "offline_exit": 0}, exits
            assert not archive.read("qa-results/q11/crash-buffer.log").strip()
            gate = json.loads(archive.read("qa-results/q11/gate.json"))
            assert gate["gate_passed"] and gate["same_app_dex_assets"]
            for mode, count in modes.items():
                assert gate[mode]["pass"] and gate[mode]["total"] == count
        results[api] = {"artifact": artifact, "sha256": expected, "crc": "pass",
                        **modes, "failures_errors_skips": 0, "dex_assets_equal": len(files),
                        "q11_q14_assets_match": True, "runner_exit": exits, "crash_buffer_empty": True}
        apis[api] = results_by_mode
    return results, previous, apis


def verify(directory):
    results, _, _ = verify_archives(directory, ARTIFACTS, MODES)
    return {"run": 46295204719, "head": "2ff2914001e4d4d635e4142ed28f8f2ce96ace2a",
            "kind": "original_ci_artifacts", "same_ids_across_api": True, "results": results}


def verify_followup(directory, followup, metadata):
    _, baseline_ids, baseline_apks = verify_archives(directory, ARTIFACTS, MODES)
    artifacts = {int(api): (row["id"], row["digest"].removeprefix("sha256:"))
                 for api, row in metadata["artifacts"].items()}
    assert artifacts.keys() == ARTIFACTS.keys()
    modes = {**MODES, "integrated": MODES["integrated"] + 1}
    results, ids, apks = verify_archives(followup, artifacts, modes)
    assert ids["offline"] == baseline_ids["offline"]
    assert ids["integrated"] == baseline_ids["integrated"] | {FOLLOWUP_CASE}
    for api, row in results.items():
        before = baseline_apks[api]["integrated"][0]
        after = apks[api]["integrated"][0]
        assert before.keys() == after.keys()
        changed = sorted(name for name in before if before[name] != after[name])
        assert changed and all(name.startswith("classes") and name.endswith(".dex") for name in changed)
        row["dex_changed_since_baseline"] = changed
        row["unchanged_asset_count"] = sum(name.startswith("assets/") for name in before)
        row["apk_sha256"] = {mode: data[1] for mode, data in apks[api].items()}
    return {"run": metadata["run"], "head": metadata["head"], "kind": "followup_ci_artifacts",
            "same_ids_across_api": True, "baseline_ids_retained": True,
            "added_integrated_case": "#".join(FOLLOWUP_CASE), "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("--followup", type=Path)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()
    if args.followup:
        if args.metadata is None:
            parser.error("--metadata is required with --followup")
        output = verify_followup(args.original, args.followup, json.loads(args.metadata.read_text()))
    else:
        output = verify(args.original)
    print(json.dumps(output, indent=2))
