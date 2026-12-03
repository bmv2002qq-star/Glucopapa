#!/usr/bin/env python3
"""Offline tests of APK reuse gate. Dummy files and stub adb only, no emulator."""
import hashlib, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import run_lifecycle_matrix as m

COMMIT='1'*40
METHODS=m.METHODS

def block(name,code,n=4):
    return '\n'.join([f'INSTRUMENTATION_STATUS: class={m.CLASS}',f'INSTRUMENTATION_STATUS: numtests={n}',f'INSTRUMENTATION_STATUS: test={name}',f'INSTRUMENTATION_STATUS_CODE: {code}'])+'\n'

def log():
    return ''.join(block(x,1)+block(x,0) for x in METHODS)+'\nOK (4 tests)\n\nINSTRUMENTATION_CODE: -1\n'

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'artifact'
        self.evidence=Path(self.tmp.name)/'result'
        (self.root/'evidence').mkdir(parents=True)
        (self.root/'evidence/commit.txt').write_text(COMMIT+'\n')
        self.lines=[]
        for p in sorted(m.EXPECTED):
            f=self.root/'qa-android'/p
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(('DUMMY ONLY:'+p).encode())
            self.lines.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+p)
        self.manifest=self.root/'evidence/apk-sha256.txt'
        self.manifest.write_text('\n'.join(self.lines)+'\n')
    def run_gate(self,output=None,serial='emulator-5554',qemu='1',api='34',code=0):
        output=log() if output is None else output
        def adb(*a):
            return {('get-serialno',):serial,('shell','getprop','ro.kernel.qemu'):qemu,('shell','getprop','ro.build.version.sdk'):api}[a]
        def run(args,**kwargs):
            if args[1]=='install':return SimpleNamespace(returncode=0)
            self.assertEqual(args[args.index('class')+1],','.join(m.CLASS+'#'+x for x in METHODS))
            return SimpleNamespace(returncode=code,stdout=output)
        with patch.object(sys,'argv',['runner',str(self.root),COMMIT,'34',str(self.evidence)]),patch.object(m,'adb',adb),patch.object(m.subprocess,'run',run),patch('builtins.print'):
            m.main()
    def reject(self,**kw):
        with self.assertRaises(RuntimeError):self.run_gate(**kw)
        self.assertFalse((self.evidence/'verified.json').exists())
    def test_good(self):
        self.run_gate();self.assertEqual(json.loads((self.evidence/'verified.json').read_text())['passed'],4)
    def test_wrong_commit(self):
        (self.root/'evidence/commit.txt').write_text('2'*40);self.reject()
    def test_corrupt(self):
        (self.root/'qa-android'/sorted(m.EXPECTED)[0]).write_bytes(b'bad');self.reject()
    def test_missing(self):
        (self.root/'qa-android'/sorted(m.EXPECTED)[0]).unlink();self.reject()
    def test_duplicate_manifest(self):
        self.manifest.write_text('\n'.join(self.lines+[self.lines[0]]));self.reject()
    def test_extra_apk(self):
        (self.root/'extra.apk').write_bytes(b'x');self.reject()
    def test_extra_path(self):
        self.manifest.write_text('\n'.join(self.lines+['0'*64+'  ../extra.apk']));self.reject()
    def test_symlink(self):
        p=self.root/'qa-android'/sorted(m.EXPECTED)[0];p.rename(p.with_suffix('.bak'));p.symlink_to(p.with_suffix('.bak'));self.reject()
    def test_wrong_device(self):self.reject(serial='physical')
    def test_wrong_kernel(self):self.reject(qemu='0')
    def test_wrong_api(self):self.reject(api='35')
    def test_duplicate_start(self):self.reject(output=block(METHODS[0],1)+log())
    def test_unexpected(self):self.reject(output=log().replace(METHODS[0],'differentTest'))
    def test_skip(self):self.reject(output=log().replace('STATUS_CODE: 0','STATUS_CODE: -3',1))
    def test_fail(self):self.reject(output=log().replace('STATUS_CODE: 0','STATUS_CODE: -2',1))
    def test_missing_pass(self):self.reject(output=log().replace(block(METHODS[0],0),''))
    def test_wrong_summary(self):self.reject(output=log().replace('OK (4 tests)','OK (3 tests)'))
    def test_terminal(self):self.reject(output=log().replace('INSTRUMENTATION_CODE: -1','INSTRUMENTATION_CODE: 0'))
    def test_exit_code(self):self.reject(code=1)
    def test_wrong_numtests(self):self.reject(output=log().replace('numtests=4','numtests=3',1))
    def test_failure_marker(self):self.reject(output=log()+'FAILURES!!!\n')

if __name__=='__main__':unittest.main(verbosity=2)
