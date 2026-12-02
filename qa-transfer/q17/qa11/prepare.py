from pathlib import Path
import hashlib, json, re, subprocess, sys, xml.etree.ElementTree as ET
p=Path(__file__).resolve().parent
root=Path('qa-android')
folder=root/'app/src/androidTest/java/org/glukopapa/v3/m00'
prefix='org.glukopapa.v3.m00.'
sha=lambda b:hashlib.sha256(b).hexdigest()
new_names={'markerReopenReadsNativeProofWithoutEventMutation','unknownMarkerIsNotClearedOrReplayed','backupBeforeProofKeepsMetadataAndUnknownState','backupAfterProofInvalidatesOldReviewEvenWithSameReceipt','changedProfileCannotExposeOrClearMarker','revokedOwnerCannotExposeOrClearMarker','revisedSnapshotNeedsNewExplicitReview','markerContainsOnlyVersionDigestAndOpaqueIdentifier','corruptMarkerFailsClosed','competingReservationsDoNotReplaceFirstMarker'}
extra_names={'qa11NativeConsumerProjectsOnlyExplicitVerifiedAssociation','qa11NativeConsumerRejectsRevokedReaderAndInvalidatedAudit'}
selected={prefix+'Q17Qa11NativeReviewInstrumentedTest':sorted(new_names),prefix+'Q17FactLinkInstrumentedTest':sorted(extra_names)}
ev=Path('evidence');ev.mkdir(exist_ok=True)
def ids(s): return set(re.findall(r'@Test\s+fun\s+(\w+)',s))
def snapshot():return {x.relative_to(root).as_posix():sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
if sys.argv[1]=='prepare':
    subprocess.run([sys.executable,str(p.parent/'integrity/prepare.py'),'prepare'],check=True,stdout=sys.stderr)
    before=snapshot()
    assert len(before)==266
    for name in ('Q17Qa11NativeReview.kt','Q17Qa11NativeReviewInstrumentedTest.kt'):
        dest=folder/name
        assert not dest.exists()
        data=(p/name).read_bytes();dest.write_bytes(data)
    assert ids((folder/'Q17Qa11NativeReviewInstrumentedTest.kt').read_text())==new_names
    f=folder/'Q17FactLinkInstrumentedTest.kt'
    old=f.read_text();add=(p/'association-tests.kt.txt').read_text()
    assert sha(old.encode())=='bfb49c3220db20267251d1b9bee0e74ef921d43f109ebeb275e6bb8e86a7b429'
    assert ids(add)==extra_names and not (ids(old)&extra_names)
    assert old.rstrip().endswith('}')
    candidate=old.rstrip()[:-1]+add+'\n}\n'
    f.write_text(candidate)
    assert ids(candidate)==ids(old)|extra_names
    after=snapshot()
    changed={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
    expected={str((folder/name).relative_to(root)) for name in ('Q17Qa11NativeReview.kt','Q17Qa11NativeReviewInstrumentedTest.kt','Q17FactLinkInstrumentedTest.kt')}
    assert changed==expected and len(after)==268
    assert all(not n.startswith('app/src/main/') for n in changed)
    (ev/'qa11-tests.json').write_text(json.dumps(selected,indent=2)+'\n')
    (ev/'qa11-source-manifest.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
    print(','.join(k+'#'+m for k,v in selected.items() for m in v))
elif sys.argv[1]=='verify':
    expected={(k,m) for k,v in selected.items() for m in v}
    cases=[c for f in (root/'app/build/outputs/androidTest-results').rglob('*.xml') for c in ET.parse(f).iter('testcase')]
    actual=[(c.get('classname'),c.get('name')) for c in cases]
    bad=[(c.get('classname'),c.get('name')) for c in cases if any(c.find(t) is not None for t in ('failure','error','skipped'))]
    assert len(actual)==len(set(actual))==len(expected)==12 and set(actual)==expected and not bad,(len(actual),expected-set(actual),bad)
    print(json.dumps({'passed':12,'failed':0,'skipped':0,'duplicates':0}))
else:raise SystemExit('unknown command')
