#!/usr/bin/env python3
"""Strict boolean confirmation guard; exact before/after hashes; isolated QA."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_ret017_strict_confirmation_audit.py")],check=True)
main=root/"app/src/main/java/org/glukopapa/v3/m00"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
patches=[
("GfV3DomainWriter.kt","73bd437178dc0a46cf11915494d0e637b23a847f3d6b381004ebf6ad1ec3f912","a7309d89dae2c905fa358c05c03a13dde2f17a52369ab924631bb9f0bd1d6f88",'payload.optBoolean("userConfirmed",false)','(payload.opt("userConfirmed")==true)'),
("GfV3CorrectionWriter.kt","c03ba61d00b4e26cce0fc4b44b64b0c7f73a8cd6ad96ea41a4776c258e9d0b2d","09115c636a7344f7b78a30d79883a982d91a3f74a3a341a6869f757cc43ab42a",'old.optBoolean("userConfirmed",false)','(old.opt("userConfirmed")==true)'),
("GfV3TrustedJournalEdit.kt","9692e9c4195417fa3334fd62d4f487897c0e62ed430a0264a7a40c55d1211152","5dc8d16f29281f67c3245de98878f2ff3f31821381ee30c54924b9cfb9918917",'original.optBoolean("userConfirmed",false)','(original.opt("userConfirmed")==true)')]
for n,b,a,x,y in patches:
    p=main/n
    assert sha(p)==b
    s=p.read_text();assert s.count(x)==1
    p.write_text(s.replace(x,y))
    assert sha(p)==a
# Combine exact existing 37 chronology cases, 20 affected consumer cases,
# two new reader cases and three strict negative controls.
# Keep selector inventory from the pinned prior workflows.
import re
def ids(path):
    return re.search(r'selector="([^"]+)"',path.read_text()).group(1).split(",")
workflows=repo/".github/workflows"
tests=ids(workflows/"q17-ret017-time-exact-matrix.yml")+ids(workflows/"q17-ret017-time-consumer-regression.yml")
tests += ["org.glukopapa.v3.m00.Q03AndroidReadOnlyTest#"+n for n in ["ret017Q03ContradictoryMealIsNotCounted","ret017ActualJournalContradictionHasNoConfirmedLabelOrTotals"]]
tests += ["org.glukopapa.v3.m00.Q04NativeDraftsInstrumentedTest#"+n for n in ["ret017StringConfirmationMustNotCreateMealFact","ret017StringConfirmationCannotAuthorizeCorrection","ret017StringConfirmationCannotAuthorizeJournalEditPreparation"]]
assert len(tests)==len(set(tests))==62
groups={}
for t in tests:
    c,m=t.split("#");groups.setdefault(c,[]).append(m)
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps(groups))
print(json.dumps({"scope":"exact three-file native type patch; 62 factual/reader regression cases","selected":len(tests),"hashes":{n:sha(main/n) for n,*_ in patches}}))
