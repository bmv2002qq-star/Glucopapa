from pathlib import Path
import hashlib,json,re,subprocess,sys,xml.etree.ElementTree as ET
p=Path(__file__).resolve().parent;root=Path('qa-android')
folder=root/'app/src/androidTest/java/org/glukopapa/v3/m00'
main=root/'app/src/main/java/org/glukopapa/v3/m00'
prefix='org.glukopapa.v3.m00.'
sha=lambda b:hashlib.sha256(b).hexdigest()
def ids(s):return set(re.findall(r'@Test\s+fun\s+(\w+)',s))
def snapshot():return {x.relative_to(root).as_posix():sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
def rep(s,old,new):
    assert s.count(old)==1,(old,s.count(old))
    return s.replace(old,new)
ev=Path('evidence');ev.mkdir(exist_ok=True)
newids={'qa13ReservationBeforeDialogAndCancellation','qa13UnresolvedMarkerBlocksAnotherDialog','qa13CommittedMarkerSurvivesReopenAndRequiresReview','qa13LateApprovalAfterCloseRetainsUnknown','qa13RestoreDuringPendingRejectsLateApproval','qa13ChangedRevisionCancellationRetainsMarker'}
if sys.argv[1]=='prepare':
    subprocess.run([sys.executable,str(p.parent/'qa11/prepare.py'),'prepare'],check=True,stdout=sys.stderr)
    before=snapshot()
    assert len(before)==268 and sha(json.dumps(before,sort_keys=True,separators=(',',':')).encode())=='6eab0fc3b70171332e1bbb6cf81da253bb0ba321c2fc0d0a94463a452f6e45eb'
    queue=main/'GfV3Q07OwnerQueue.kt';q=queue.read_text()
    q=rep(q,'    private data class Pending(','''    // Existing constructors and MainActivity remain unchanged.
    private var recovery:GfV3Q07RecoveryReservation?=null
    internal constructor(facts:GfV3Q07InjectionFacts,storage:GfV3Storage,
        installer:GfV3Q07ModuleInstaller?,recovery:GfV3Q07RecoveryReservation,
        onConfirm:(String,(Boolean)->Unit)->Unit
    ):this(facts,storage,installer,onConfirm){this.recovery=recovery}

    private data class Pending(''')
    q=rep(q,'                pending.clear()\n                pending[ticket]=p','''                if(!activationOnly) recovery?.reserve(ticket,snap.getString("profileId"),snap.getLong("revision"),epoch)
                pending.clear()
                pending[ticket]=p''')
    q=rep(q,'if(!approved)finish(ticket,"CANCELLED",JSONObject().put("accepted",false).put("code","OWNER_CANCELLED"))','if(!approved)cancelBeforeApply(ticket,p)')
    q=rep(q,'    private fun finish(ticket:String,state:String,result:JSONObject) = synchronized(lock) {','''    private fun cancelBeforeApply(ticket:String,p:Pending) {
        fun result()=JSONObject().put("accepted",false).put("code","OWNER_CANCELLED")
        val observer=recovery
        if(observer==null || p.activationOnly){finish(ticket,"CANCELLED",result());return}
        GfV3RestoreFence.ifCurrent(p.restoreEpoch,{
            finish(ticket,"CANCELLED",result())
        },{
            synchronized(lock){
                // Same lock as positive callback's PENDING -> APPLYING transition.
                if(!closed && pending[ticket]===p && p.state=="PENDING"){
                    p.state="CANCELLED";p.result=result()
                    try{observer.cancelledBeforeApply(ticket,p.request.getString("profileId"),
                        p.request.getLong("expectedRevision"),p.restoreEpoch)}
                    catch(_:Exception){p.result=result().put("code","OWNER_CANCELLED_REVIEW_REQUIRED")}
                }
            }
        })
    }
    private fun finish(ticket:String,state:String,result:JSONObject) = synchronized(lock) {''')
    queue.write_text(q)
    new=main/'GfV3Q07RecoveryReservation.kt'
    assert not new.exists();new.write_bytes((p/new.name).read_bytes())
    h=folder/'Q17Qa11NativeReview.kt'
    h.write_text(rep(h.read_text(),'}\n\n/** Test-only consumer of Q13',(p/'reservation-adapter.kt.txt').read_text()+'}\n\n/** Test-only consumer of Q13'))
    f=folder/'Q17Qa11NativeReviewInstrumentedTest.kt';old=f.read_text();a=(p/'queue-tests.kt.txt').read_text()
    assert ids(a)==newids and not(ids(old)&newids) and old.rstrip().endswith('}')
    candidate=old.rstrip()[:-1]+a+'\n}\n';assert ids(candidate)==ids(old)|newids;f.write_text(candidate)
    after=snapshot();expected={str(x.relative_to(root)) for x in (queue,new,h,f)}
    assert {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}==expected and len(after)==269
    classes=['Q07RinFastNativeIntegrationInstrumentedTest','Q07RinFastModuleInstallerInstrumentedTest','Q17Qa10Q07ReceiptInstrumentedTest','Q17Qa11NativeReviewInstrumentedTest','GfV3LegacyOwnerEpochInstrumentedTest']
    selected={prefix+k:sorted(ids((folder/(k+'.kt')).read_text())) for k in classes}
    assert newids<=set(selected[prefix+'Q17Qa11NativeReviewInstrumentedTest']) and all(selected.values())
    (ev/'qa13-tests.json').write_text(json.dumps(selected,indent=2)+'\n')
    (ev/'qa13-source-manifest.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
    print(','.join(k+'#'+m for k,v in selected.items() for m in v))
elif sys.argv[1]=='verify':
    selected=json.loads((ev/'qa13-tests.json').read_text())
    expected={(k,m) for k,v in selected.items() for m in v}
    cases=[c for f in (root/'app/build/outputs/androidTest-results').rglob('*.xml') for c in ET.parse(f).iter('testcase')]
    actual=[(c.get('classname'),c.get('name')) for c in cases]
    bad=[(c.get('classname'),c.get('name')) for c in cases if any(c.find(t) is not None for t in ('failure','error','skipped'))]
    assert len(actual)==len(set(actual))==len(expected) and set(actual)==expected and not bad,(len(actual),expected-set(actual),bad)
    print(json.dumps({'passed':len(expected),'failed':0,'skipped':0,'duplicates':0}))
else:raise SystemExit('unknown command')
