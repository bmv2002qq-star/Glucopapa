from pathlib import Path
import hashlib,json,re,subprocess,sys,xml.etree.ElementTree as ET
p=Path(__file__).resolve().parent
root=Path('qa-android')
folder=root/'app/src/androidTest/java/org/glukopapa/v3/m00'
prefix='org.glukopapa.v3.m00.'
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def ids(s):return set(re.findall(r'@Test\s+fun\s+(\w+)',s))
def snapshot():return {x.relative_to(root).as_posix():sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
selected={prefix+'Q17Qa11NativeReviewInstrumentedTest':sorted({'qa12WebReopenShowsUnknownWithoutWriting','qa12WebConfirmedProofUsesMinimalProjection','qa12WebRevocationAndProfileSwitchHidePriorProof','qa12WebRestoreBeforeProofRemovesDisplayedConfirmation','qa12WebCloseRevokesRetainedBridge','qa12WebRestrictsNavigationAndProjection'}),prefix+'Q17FactLinkInstrumentedTest':sorted({'qa12WebAssociationRequiresExplicitVerifiedNativeLink','qa12WebAssociationRevocationAndAuditInvalidationRemoveStatus'})}
ev=Path('evidence');ev.mkdir(exist_ok=True)
if sys.argv[1]=='prepare':
    subprocess.run([sys.executable,str(p.parent/'qa11/prepare.py'),'prepare'],check=True,stdout=sys.stderr)
    before=snapshot()
    assert len(before)==268 and canonical(before)=='6eab0fc3b70171332e1bbb6cf81da253bb0ba321c2fc0d0a94463a452f6e45eb'
    source='Q17Qa12OfflineReadbackWeb.kt'
    target=folder/source
    assert not target.exists()
    target.write_bytes((p/source).read_bytes())
    for name,add in [('Q17Qa11NativeReviewInstrumentedTest','receipt-tests.kt.txt'),('Q17FactLinkInstrumentedTest','association-tests.kt.txt')]:
        f=folder/(name+'.kt');old=f.read_text();extra=(p/add).read_text()
        newids=set(selected[prefix+name])
        assert ids(extra)==newids and not (ids(old)&newids)
        assert old.rstrip().endswith('}')
        new=old.rstrip()[:-1]+extra+'\n}\n'
        assert ids(new)==ids(old)|newids
        f.write_text(new)
    after=snapshot()
    changed={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
    expected={str((folder/n).relative_to(root)) for n in [source,'Q17Qa11NativeReviewInstrumentedTest.kt','Q17FactLinkInstrumentedTest.kt']}
    assert changed==expected and len(after)==269 and all(not n.startswith('app/src/main/') for n in changed)
    (ev/'qa12-tests.json').write_text(json.dumps(selected,indent=2)+'\n')
    (ev/'qa12-source-manifest.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
    print(','.join(k+'#'+m for k,v in selected.items() for m in v))
elif sys.argv[1]=='verify':
    expected={(k,m) for k,v in selected.items() for m in v}
    cases=[c for f in (root/'app/build/outputs/androidTest-results').rglob('*.xml') for c in ET.parse(f).iter('testcase')]
    actual=[(c.get('classname'),c.get('name')) for c in cases]
    bad=[(c.get('classname'),c.get('name')) for c in cases if any(c.find(t) is not None for t in ('failure','error','skipped'))]
    assert len(actual)==len(set(actual))==len(expected)==8 and set(actual)==expected and not bad,(len(actual),expected-set(actual),bad)
    print(json.dumps({'passed':8,'failed':0,'skipped':0,'duplicates':0}))
else:raise SystemExit('unknown command')
