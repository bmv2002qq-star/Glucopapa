from pathlib import Path
import hashlib,base64,gzip,json,zipfile,subprocess,re,sys,xml.etree.ElementTree as ET
sha=lambda b:hashlib.sha256(b).hexdigest()
root=Path('qa-android')
evidence=Path('evidence')
evidence.mkdir(exist_ok=True)
p=Path(__file__).parent
if sys.argv[1]=='prepare':
    base=Path('unified')
    m=json.loads((base/'source-manifest.json').read_text())
    assert len(m)==266
    assert sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())=='b3580e7a1fd8b32750c42b93127b1050485a335259c9562ae0694e7f5877372d'
    raw=(base/'tests.json').read_bytes()
    assert sha(raw)=='f20b4a4f2018f8d4fd9a4d84d1e248646603339d2ce706eab8fe8b5b9a13ed4b'
    ids=json.loads(raw)
    assert sum(map(len,ids.values()))==153
    with zipfile.ZipFile(base/'android.zip') as z:
        assert z.testzip() is None and len(z.namelist())==266 and set(z.namelist())==set(m)
        for n,h in m.items():
            b=z.read(n);assert sha(b)==h
            rel=Path(n);assert not rel.is_absolute() and '..' not in rel.parts
            dest=root/rel;assert not dest.exists()
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
    raw=base64.b64decode((p/'patch.b64').read_text().strip(),validate=True)
    assert sha(raw)=='3d78d9ae03b3d815684c7711f9991407df24042179038d3519c53ba34ecb3fab'
    patch=gzip.decompress(raw)
    assert sha(patch)=='113f45ba15b526cf22c22e5fee88fe4dc16a28167ba851b4e9a0975076a9af4b'
    f=evidence/'candidate.patch';f.write_bytes(patch)
    subprocess.run(['patch','-p1','--batch','--fuzz=0','-i',str(f.resolve())],cwd=root,check=True,stdout=sys.stderr)
    actual={n:sha((root/n).read_bytes()) for n in m}
    changes={n:h for n,h in actual.items() if h!=m[n]}
    expected={'app/src/androidTest/java/org/glukopapa/v3/m00/Q16ReadAdapterInstrumentedTest.kt':'05d7d88374fd78160d593c24bfbfa867a316cd09e4ada7d1ef1a6c2fb93b8cc2','app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt':'bfb49c3220db20267251d1b9bee0e74ef921d43f109ebeb275e6bb8e86a7b429','app/src/androidTest/java/org/glukopapa/v3/m00/Q17Qa10Q07ReceiptInstrumentedTest.kt':'21f21083f58a067dc152e08e8c1f1f97243ec3d66af2f3c07a4164540d1ae91d','app/src/main/java/org/glukopapa/v3/m00/GfV3Q07ReceiptPort.kt':'5a44518516340dc2180f5ff6c62abee603bbe994dfe6588e3c34b462912b81f1','app/src/main/java/org/glukopapa/v3/m00/GfV3Q17FactLinks.kt':'d8676f669ea2b95dd9652691106500231d4b2dc00b356ebbf337162cf38c9271'}
    assert changes==expected and {n.relative_to(root).as_posix() for n in root.rglob('*') if n.is_file()}==set(m)
    names={'Q17ReceiptReadbackInstrumentedTest','Q17Qa10Q07ReceiptInstrumentedTest','Q17FactLinkInstrumentedTest','Q07RinFastNativeIntegrationInstrumentedTest','Q13FactEvidenceInstrumentedTest','Q16ReadAdapterInstrumentedTest','Q16ResearchLinkWriterInstrumentedTest'}
    additions={'Q17FactLinkInstrumentedTest':{'missingLinkAuditIsNotAcceptedByQ13OrReplayed','wrongLinkAuditOwnerIsNotAcceptedByQ13'},'Q17Qa10Q07ReceiptInstrumentedTest':{'originalReceiptDigestSurvivesLegitimateCorrectionButRejectsMismatch','originalReceiptRejectsMissingFirstCorrectionAudit'}}
    selected={}
    for k,v in ids.items():
        c=k.split('.')[-1]
        if c not in names:continue
        src=root/'app/src/androidTest/java/org/glukopapa/v3/m00'/f'{c}.kt'
        declared=set(re.findall(r'@Test\s+fun\s+(\w+)',src.read_text()))
        selected[k]=sorted(set(v)|additions.get(c,set()))
        assert set(selected[k])<=declared
    assert len(selected)==7 and sum(map(len,selected.values()))==33
    (evidence/'tests.json').write_text(json.dumps(selected,indent=2))
    (evidence/'source-manifest.json').write_text(json.dumps(actual,sort_keys=True,indent=2))
    print(','.join(k+'#'+v for k,vs in selected.items() for v in vs))
elif sys.argv[1]=='verify':
    expected={(k,v) for k,vs in json.loads((evidence/'tests.json').read_text()).items() for v in vs}
    cases=[c for f in (root/'app/build/outputs/androidTest-results').rglob('*.xml') for c in ET.parse(f).iter('testcase')]
    actual=[(c.get('classname'),c.get('name')) for c in cases]
    bad=[(c.get('classname'),c.get('name')) for c in cases if any(c.find(n) is not None for n in ('failure','error','skipped'))]
    assert len(actual)==len(set(actual))==len(expected)==33 and set(actual)==expected and not bad,(len(actual),expected-set(actual),bad)
    print(json.dumps({'passed':33,'failed':0,'skipped':0,'duplicates':0}))
else:raise SystemExit('unknown command')
