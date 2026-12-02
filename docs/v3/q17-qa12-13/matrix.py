"""Compose stage totals without counting any test twice or hiding its original SHA."""
import json
from pathlib import Path
import sys

initial, readback, final, qa13 = [json.loads(Path(f).read_text()) for f in sys.argv[1:]]
original = qa13["cases"]
correction = {
    k: {"status": v, "sha": initial["commit"], "run": initial["run"]}
    for k, v in initial["api"]["31"]["tests"].items() if k in original
}
qa13_rows = {k: {"status": v, "sha": qa13["commit"], "run": qa13["run"]} for k, v in original.items()}
qa13_rows.update(correction)
qa12_rows = {
    k: {"status": v, "sha": readback["commit"], "run": readback["run"]}
    for k, v in readback["api"]["31"]["tests"].items()
}
for k, state in final["api"]["31"]["tests"].items():
    qa12_rows[k] = {"status": state, "sha": final["commit"], "run": final["run"]}
apis = {"31": {"QA-12": qa12_rows, "QA-13": qa13_rows}}
assert len(qa12_rows) == 8 and len(qa13_rows) == 43
for api in ("34", "35", "36"):
    cases = final["api"][api]["tests"]
    assert cases.keys() == qa12_rows.keys() | qa13_rows.keys()
    apis[api] = {
        stage: {key: {"status": cases[key], "sha": final["commit"], "run": final["run"]}
                for key in group}
        for stage, group in apis["31"].items()
    }
totals = {api: {stage: {"passed": sum(v["status"] == "PASS" for v in cases.values()),
                       "total": len(cases)}
                for stage, cases in groups.items()} for api, groups in apis.items()}
print(json.dumps({"totals": totals, "results": apis}, ensure_ascii=False, indent=2))
