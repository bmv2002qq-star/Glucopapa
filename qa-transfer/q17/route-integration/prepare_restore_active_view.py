#!/usr/bin/env python3
"""Correct the restore test's object-lifetime assumption. No application changes."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_native_visibility_guard.py")],check=True)
activity=root/"app/src/main/java/org/glukopapa/v3/m00/GfV3Q17PlateActivity.kt"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(activity)=="bf8e0a99c45b42866beec0dae35e9b9fc7e125ddbaa1565b03356102aac3f322"
assert digest(test)=="02cd9bb0084a657688811b9da53148184c0338617cc58fdd3015c4925855a175"
old=test.read_text()
anchor='''                assertSame("Restoration must not silently replace the active WebView",w,q17RouteWeb(s))
                val restoredDraft=GfV3Q17ReadContext(storage,GfV3Q04NutritionDrafts(helper)).readDraft()
                assertEquals("QA backup plate",restoredDraft.getJSONArray("plate").getJSONObject(0).getString("name"))
                q17RouteHas(w,"QA backup plate")
                q17AwaitNativeReveal(s,w)
                assertEquals("false",q17RouteEval(w,"document.getElementById('plannedFoods').textContent.includes('QA changed plate')"))'''
new='''                val restoredDraft=GfV3Q17ReadContext(storage,GfV3Q04NutritionDrafts(helper)).readDraft()
                assertEquals("QA backup plate",restoredDraft.getJSONArray("plate").getJSONObject(0).getString("name"))
                // onPause/onResume deliberately destroys and recreates WebView.
                // Check the CURRENT attached view and actual native reveal,
                // not the identity of a view captured before restore.
                var verified=false
                val deadline=android.os.SystemClock.elapsedRealtime()+20000
                while(!verified && android.os.SystemClock.elapsedRealtime()<deadline){
                    val latch=java.util.concurrent.CountDownLatch(1)
                    val accepted=java.util.concurrent.atomic.AtomicBoolean(false)
                    s.onActivity{a->
                        val container=a.findViewById<android.view.ViewGroup>(android.R.id.content)
                        val active=container.getChildAt(0) as? android.webkit.WebView
                        if(active==null || !active.isAttachedToWindow || !active.isShown ||
                            active.url!="https://gpv3-q17.local/"){
                            latch.countDown()
                        }else{
                            active.evaluateJavascript("(function(){const p=document.getElementById('plannedFoods');return !!p && p.textContent.includes('QA backup plate') && !p.textContent.includes('QA changed plate');})()"){answer->
                                val cover=container.findViewWithTag<android.widget.TextView>("q17-native-unavailable")
                                accepted.set(answer=="true" && container.getChildAt(0)===active &&
                                    active.isAttachedToWindow && active.isShown &&
                                    cover?.visibility==android.view.View.GONE &&
                                    active.importantForAccessibility==android.view.View.IMPORTANT_FOR_ACCESSIBILITY_AUTO)
                                latch.countDown()
                            }
                        }
                    }
                    verified=latch.await(1000,java.util.concurrent.TimeUnit.MILLISECONDS)&&accepted.get()
                    if(!verified)Thread.sleep(250)
                }
                assertTrue("Restored draft must actually be visible on the current attached WebView; no stale plate",verified)'''
assert old.count(anchor)==1
test.write_text(old.replace(anchor,new,1))
method="q17ActualPlateReadsRestoredDraftWithoutReplayingWrites"
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({"org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":[method]}))
print(json.dumps({"scope":"restore test only: current visible view rather than obsolete object identity","applicationSha256":digest(activity),"testSha256":digest(test),"selected":[method]}))
