"""Verify the original Q16 Android XML and APK receipts without rerunning CI."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

APIS = (31, 34, 35, 36)
ROOT = "qa-results/v042"
BASELINE_ARTIFACTS = {
    31: (15527125214, "9c2412ca0393feafa8633e7d782bfc50564d06167b90920420350036940a78b4"),
    34: (15529402498, "6b452d3ce35f6a1d587b7e86eb4a9e8b7f9eca5796142ed828dc62b09f79f877"),
    35: (15527072649, "d3043f2ff2d4bbdd7024d7df27d9add803b023d5bce925a5d6067b0e5c526dea"),
    36: (15526928768, "e96f4eba1ce420da8e72c591d727be4b20f660abf935a7a8257d5746cf0dc41c"),
}
ADDED = {
    ("org.glukopapa.v3.m00.Q14MealEvidenceInstrumentedTest", name)
    for name in (
        "q16TraversalAuditRejectsReplayedPlacedPage",
        "q16Q07ValidSettingAndInjectionDoNotImplyAssociation",
        "q16Q07RestoredHistoryRechecksReceiptsWithoutAssignment",
        "q16OriginalDeclarationBoundBeforeCorrections",
    )
}


def digest(data):
    return sha256(data).hexdigest()


def read_mode(archive, mode, expected):
    prefix = f"{ROOT}/{mode}/outputs"
    xml = [name for name in archive.namelist()
           if name.startswith(prefix + "/androidTest-results/") and name.endswith(".xml")]
    assert len(xml) == 1, xml
    xml_data = archive.read(xml[0])
    test_report = ET.fromstring(xml_data)
    cases = list(test_report.iter("testcase"))
    ids = {(case.attrib["classname"], case.attrib["name"]) for case in cases}
    assert len(cases) == len(ids) == int(test_report.attrib["tests"]) == expected, mode
    assert not any(list(test_report.iter(kind)) for kind in ("failure", "error", "skipped")), mode
    apk_data = archive.read(f"{prefix}/apk/debug/app-debug.apk")
    with ZipFile(BytesIO(apk_data)) as apk:
        assert apk.testzip() is None, mode
        files = {
            name: digest(apk.read(name))
            for name in apk.namelist()
            if not name.endswith("/") and (name.startswith("assets/") or
                                            name.startswith("classes") and name.endswith(".dex"))
        }
    test_apk = archive.read(f"{prefix}/apk/androidTest/debug/app-debug-androidTest.apk")
    with ZipFile(BytesIO(test_apk)) as apk:
        assert apk.testzip() is None, mode
    return ids, files, {"app": digest(apk_data), "instrumentation": digest(test_apk), "xml": digest(xml_data)}


def verify(directory, artifacts, integrated):
    report, reference_ids, asset_hashes = {}, {}, {}
    for api in APIS:
        artifact, expected_sha = artifacts[api]
        source = directory / f"api{api}.zip"
        assert digest(source.read_bytes()) == expected_sha, source
        with ZipFile(source) as archive:
            assert archive.testzip() is None, api
            totals = {"integrated": integrated, "offline": 8}
            outputs = {}
            for mode, count in totals.items():
                ids, files, apk_sha = read_mode(archive, mode, count)
                assert reference_ids.setdefault(mode, ids) == ids, (api, mode)
                outputs[mode] = (files, apk_sha)
            contents = outputs["integrated"][0]
            assert contents == outputs["offline"][0], api
            asset_hashes[api] = {name: value for name, value in contents.items() if name.startswith("assets/")}
            exits = json.loads(archive.read(f"{ROOT}/exit.json"))
            assert exits == {"integrated_exit": 0, "offline_exit": 0}, (api, exits)
            gate = json.loads(archive.read("qa-results/q11/gate.json"))
            assert gate["gate_passed"] and gate["same_app_dex_assets"], api
            for mode, expected in totals.items():
                assert gate[mode]["pass"] and gate[mode]["total"] == expected, (api, mode)
            crash = archive.read("qa-results/q11/crash-buffer.log")
            assert b"org.glukopapa.v3.m00" not in crash, api
        report[api] = {"artifact": artifact, "sha256": expected_sha, **totals,
                       "failures_errors_skips": 0, "crc": "PASS", "dex_assets_parity": len(contents),
                       "assets": len(asset_hashes[api]), "crash_buffer_empty": not crash.strip(),
                       "runner_exit": exits, "output_sha256": {mode: out[1] for mode, out in outputs.items()}}
    return report, reference_ids, asset_hashes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("--candidate", type=Path)
    cli.add_argument("--metadata", type=Path)
    args = cli.parse_args()
    baseline, baseline_ids, baseline_assets = verify(args.baseline, BASELINE_ARTIFACTS, 284)
    output = {"baseline": {"run": 46715677309, "sha": "666c059a63293b94394a3387def8712d6c9525c1",
                           "api_results": baseline, "total": 1168}}
    if args.candidate:
        if args.metadata is None:
            cli.error("--metadata is required with --candidate")
        metadata = json.loads(args.metadata.read_text())
        artifacts = {int(api): (row["id"], row["digest"].removeprefix("sha256:"))
                     for api, row in metadata["artifacts"].items()}
        report, ids, assets = verify(args.candidate, artifacts, 288)
        assert ids["integrated"] == baseline_ids["integrated"] | ADDED
        assert ids["offline"] == baseline_ids["offline"]
        assert assets == baseline_assets
        output["candidate"] = {"run": metadata["run"], "sha": metadata["sha"], "api_results": report,
                               "total": 1184, "previous_test_ids_retained": True,
                               "new_test_ids": ["#".join(pair) for pair in sorted(ADDED)],
                               "same_apk_assets_as_baseline": True}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
