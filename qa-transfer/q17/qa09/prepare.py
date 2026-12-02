#!/usr/bin/env python3
"""Verify package and prepare isolated Android source + test, no network or execution."""
from pathlib import Path, PurePosixPath
import sys, hashlib, json, zipfile, io
root=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok: raise SystemExit(msg)
for line in (root/'SHA256SUMS').read_text().splitlines():
    h,name=line.split('  ',1); p=root/name
    require(p.is_file() and sha(p.read_bytes())==h,'PACKAGE SHA mismatch: '+name)
p=root/'01_source/q16-recovered-q14-v043-source.zip'
require(sha(p.read_bytes())=='8fb979bce664ffcdcce0c9b3f2cee226014f157748d878f336192adb61eb720a','outer SHA mismatch')
with zipfile.ZipFile(p) as z:
    b=z.read('android-source.zip'); m=json.loads(z.read('source-manifest.json'))
require(sha(b)=='501b7f6b901a15fe6a632dc64e81aed56c8be75fd74528041f307756bcbcc1b5','inner SHA mismatch')
with zipfile.ZipFile(io.BytesIO(b)) as z:
    fs=m['files']; names=z.namelist(); require(len(fs)==231 and len(names)==231 and set(names)=={f['path'] for f in fs},'manifest paths mismatch')
    for f in fs:
        n=f['path']; q=PurePosixPath(n); require(not q.is_absolute() and '..' not in q.parts and '\\' not in n,'unsafe path')
        data=z.read(n); require(len(data)==f['bytes'] and sha(data)==f['sha256'],'source SHA mismatch: '+n)
    print('PASS 231/231 original source files; package SHA verified')
    if len(sys.argv)==1: sys.exit(0)
    require(len(sys.argv)==2,'usage: python3 prepare.py [NEW_DIR]')
    dest=Path(sys.argv[1]).resolve(); require(not dest.exists(),'destination must not exist')
    dest.mkdir(parents=True)
    for f in fs:
        dst=dest/f['path']; dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(f['path']))
    test=root/'02_current/androidTest/Q17ReceiptReadbackInstrumentedTest.kt'; dst=dest/'app/src/androidTest/java/org/glukopapa/v3/m00'/test.name
    require(not dst.exists(),'candidate collision');dst.write_bytes(test.read_bytes())
    print('Prepared:',dest,'test SHA:',sha(test.read_bytes()))
    print('Android tests NOT RUN. Use disposable emulator only.')
