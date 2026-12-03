#!/usr/bin/env python3
"""Reconstruct the exact accepted ordinary QA tree; no build, emulator or network."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[3]
TRANSFER = REPO / 'qa-transfer/q17'
TREE = REPO / 'qa-android'
PAYLOADS = {
    'integration': ('b31f5fb3dddbd166c9bdb97b5a67ed8b5dd23d6b2fd0c32d96bbd528d89cb804', {
        'GfV3Q13AssociationPage.kt', 'Q17InTransactionStopTest.kt', 'Q17QaTransactionBarrier.kt',
        'history-tests.kt.txt', 'prepare.py', 'prepare_fault.py', 'run.sh', 'tests.json', 'verify_instrument.py'}),
    'completed-snapshot': ('1d7110da3c0b102cc8478ebfabf7c0b203a33038bbd9a816dd94cd31801a2636', {
        'GfV3Q13ConfirmedLinkHost.kt', 'snapshot-tests.kt.txt', 'prepare.py', 'tests.json'}),
}
EXPECTED = 'c85679bc287fb58dd65b05f3cb2b7be6673ff3bd88e55650f245ab0d83e6149c'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(*args):
    return subprocess.check_output([sys.executable, *map(str, args)], cwd=REPO, text=True)

def main():
    require(sys.flags.optimize == 0, 'upstream assertions must remain active')
    require(not TREE.exists(), 'qa-android already exists; use a fresh checkout, no overwrite')
    payloads = {}
    for name, (expected, keys) in PAYLOADS.items():
        root = TRANSFER / name
        raw = (root / 'payload.json.gz').read_bytes()
        require(digest(raw) == expected, f'{name}: payload SHA mismatch')
        files = json.loads(gzip.decompress(raw))
        require(set(files) == keys, f'{name}: unexpected inventory')
        for filename, content in files.items():
            require(Path(filename).name == filename and isinstance(content, str), 'invalid payload entry')
            dest = root / filename
            require(not dest.is_symlink(), f'{dest}: symlink')
            require(not dest.exists() or dest.read_bytes() == content.encode(), f'{dest}: existing different content')
        payloads[name] = files
    run(TRANSFER / 'owner-review/prepare.py', 'prepare', '31')
    for name, files in payloads.items():
        for filename, content in files.items():
            (TRANSFER / name / filename).write_bytes(content.encode())
    accepted = json.loads(run(TRANSFER / 'integration/prepare.py', 'qa-android'))
    require(accepted['canonicalManifest'] == '987bd21024027db279f284e53d7fed2ccbee369bd4cc3fd31a71a0e602f04889', 'integration manifest mismatch')
    candidate = json.loads(run(TRANSFER / 'completed-snapshot/prepare.py', 'qa-android'))
    require(candidate['candidate'] == EXPECTED, 'snapshot manifest mismatch')
    files = {p.relative_to(TREE).as_posix(): digest(p.read_bytes()) for p in TREE.rglob('*') if p.is_file()}
    canonical = digest(json.dumps(files, sort_keys=True, separators=(',', ':')).encode())
    require(len(files) == 273 and canonical == EXPECTED, 'final tree inventory or SHA mismatch')
    print(json.dumps({'status':'RESTORED_ORDINARY_QA_ONLY','files':len(files),'canonicalManifest':canonical,'androidTestsRun':0}, indent=2))

if __name__ == '__main__':
    main()
