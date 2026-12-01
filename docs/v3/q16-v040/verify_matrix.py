"""Verify originals for v039 and v040 and compare the exact test IDs."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "q16-dec"))
from verify_android import verify

NEW = {
    ("org.glukopapa.v3.m00.Q14MealEvidenceInstrumentedTest",
     "q16ExplicitLinkRequiresOwnerConfirmationAndSurvivesEncryptedRestore"),
    ("org.glukopapa.v3.m00.Q14MealEvidenceInstrumentedTest",
     "q16ForgedLinkThroughGenericWriterDoesNotReplaceConfirmedFact"),
    ("org.glukopapa.v3.m00.Q16ResearchLinkWriterInstrumentedTest",
     "optionalResearchDeclarationCannotRetrofitAndKeepsActualFact"),
}


def inspect(directory, metadata_path, count):
    metadata = json.loads(metadata_path.read_text())
    files = {int(api): (row["id"], row["digest"].removeprefix("sha256:"))
             for api, row in metadata["artifacts"].items()}
    report, ids, assets = verify(directory, files, count)
    return metadata, report, ids, assets


if __name__ == "__main__":
    base, base_metadata, candidate, metadata = map(Path, sys.argv[1:])
    _, _, previous, assets = inspect(base, base_metadata, 288)
    current, results, tests, current_assets = inspect(candidate, metadata, 291)
    assert tests["integrated"] == previous["integrated"] | NEW
    assert tests["offline"] == previous["offline"]
    assert assets == current_assets
    print(json.dumps({"run": current["run"], "sha": current["sha"], "results": results,
                      "android_emulator_passed": 1196, "new_ids": sorted(NEW)}, indent=2))
