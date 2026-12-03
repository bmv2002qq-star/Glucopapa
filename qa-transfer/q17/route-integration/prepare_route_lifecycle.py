#!/usr/bin/env python3
"""Extend verified Q17 read-only route with real lifecycle, restore and isolation QA.
Application source is byte-identical to accepted API31 route; test fixtures only.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_actual_plate_route.py")],check=True)
expected={
"app/src/main/java/org/glukopapa/v3/m00/MainActivity.kt":"da9f9ba4366932d23f1198806978179f0e55aabf34f3f52b3bc1d31b66e0ba21",
"app/src/main/java/org/glukopapa/v3/m00/GfV3Q17PlateActivity.kt":"596b4ef6e0bafb4560b99991c822b372a0705bb8254dbdf3877b95dd3288776c",
"app/src/main/AndroidManifest.xml":"7992c96e1af2a2c783680cfc61442c101c38781a736d914852d36d285e4e5067",
"app/src/main/assets/www/q04/nutrition.html":"5d4100e1037f621fd0995ba4a0aee4b8e4a249276c084b578953408ae781e8e3",
"app/src/main/assets/www/q17/plate.html":"b67f78e56a06aafe6918344780cbdf1beebc2335053a14886e39da8f45dfb9b8",
"app/src/main/assets/www/q17/plate-route.js":"48d4d64595a6d3aecc80f964ab84faaf35c8bff5f00c6fd8b7afee6f7087fcfd",
"app/src/main/assets/www/q17/q17-draft-display.js":"57524ae0c347cb3da9de0fe3ffefacef2b50a67b4644f9ef7340f8878883af3b",
"app/src/main/assets/www/q17/q17-plate-view.js":"b2b550430e162acbeda26b06f3c13e0a32c8d3bdcd37628f606bff6460552027",
"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt":"a3344d3dbe778f2eec6f0751b2a58874bd37ebceb5d463b209ff2623fa007ea5",
}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in expected.items(): assert digest(root/p)==h,(p,"unexpected baseline")
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
old=test.read_text()
addition=r'''
    private fun q17RouteSave(label:String,key:String){
        val drafts=GfV3Q04NutritionDrafts(helper)
        val stamp=GfV3Q17ReadContext(storage,drafts).readDraft()
        val plate=JSONArray().put(JSONObject().put("kind","manual").put("name",label)
            .put("carbs",0).put("protein",3).put("fat",4).put("kcal",48))
        drafts.save(JSONObject().put("kind","plate").put("value",plate)
            .put("expectedRevision",stamp.getLong("revision"))
            .put("expectedRestoreEpoch",stamp.getString("restoreEpoch"))
            .put("expectedProfileToken",stamp.getString("profileToken"))
            .put("idempotencyKey",key).toString())
    }
    private fun q17RouteWeb(s:androidx.test.core.app.ActivityScenario<GfV3Q17PlateActivity>):android.webkit.WebView{
        val out=java.util.concurrent.atomic.AtomicReference<android.webkit.WebView>()
        s.onActivity{a->out.set(a.findViewById<android.view.ViewGroup>(android.R.id.content).getChildAt(0) as android.webkit.WebView)}
        return out.get()
    }
    private fun q17RouteEval(w:android.webkit.WebView,js:String):String{
        val instr=androidx.test.platform.app.InstrumentationRegistry.getInstrumentation()
        val latch=java.util.concurrent.CountDownLatch(1)
        val out=java.util.concurrent.atomic.AtomicReference<String>()
        instr.runOnMainSync{w.evaluateJavascript(js){v->out.set(v);latch.countDown()}}
        if(!latch.await(10,java.util.concurrent.TimeUnit.SECONDS)){
            val main=android.os.Looper.getMainLooper().thread
            val trace=main.stackTrace.joinToString("\n")
            val dump=runCatching{instr.uiAutomation.executeShellCommand("logcat -d -t 300").use{fd->java.io.FileInputStream(fd.fileDescriptor).bufferedReader().use{it.readText()}}}.getOrDefault("unavailable")
            android.util.Log.e("Q17_ROUTE_QA","JS callback timeout; main="+main.state+"\n"+trace+"\n"+dump.takeLast(12000))
            fail("Q17 JS timeout; main="+main.state+"; "+trace.take(1500))
        }
        return out.get()
    }
    private fun q17RouteWait(w:android.webkit.WebView,condition:String){
        repeat(80){if(q17RouteEval(w,"!!document.getElementById('plannedFoods') && ("+condition+")")=="true")return;Thread.sleep(250)}
        fail("Q17 route condition: "+condition)
    }
    private fun q17RouteHas(w:android.webkit.WebView,label:String){
        q17RouteWait(w,"document.getElementById('plannedFoods').textContent.includes("+JSONObject.quote(label)+")")
    }

    @Test fun q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile(){
        q17RouteSave("QA before pause","qa17-lifecycle-before")
        androidx.test.core.app.ActivityScenario.launch(GfV3Q17PlateActivity::class.java).use{s->
            val before=storage.revision()
            val first=q17RouteWeb(s)
            q17RouteHas(first,"QA before pause")
            assertEquals(before,storage.revision())
            s.moveToState(androidx.lifecycle.Lifecycle.State.STARTED)
            s.onActivity{a->assertEquals(0,a.findViewById<android.view.ViewGroup>(android.R.id.content).childCount)}
            q17RouteSave("QA after pause","qa17-lifecycle-after")
            val changed=storage.revision()
            s.moveToState(androidx.lifecycle.Lifecycle.State.RESUMED)
            val second=q17RouteWeb(s)
            assertNotSame(first,second)
            q17RouteHas(second,"QA after pause")
            assertEquals("false",q17RouteEval(second,"document.getElementById('plannedFoods').textContent.includes('QA before pause')"))
            assertEquals(changed,storage.revision())
            // Test-only loss of profile; not an application profile mutation API.
            GfV3RestoreFence.restore{
                helper.writableDatabase.execSQL("UPDATE v3_meta SET profile_id=NULL, timezone=NULL WHERE id=1")
            }
            q17RouteWait(second,"document.getElementById('readStatus').textContent==='Данные недоступны' && document.getElementById('plannedFoods').textContent.trim()===''")
            assertEquals(changed,storage.revision())
            assertEquals(0,count("v3_events"));assertEquals(0,count("v3_meal_sessions"))
        }
    }

    @Test fun q17ActualPlateReadsRestoredDraftWithoutReplayingWrites(){
        q17RouteSave("QA backup plate","qa17-restore-before")
        val savedRevision=storage.revision()
        val snapshot=GfV3EncryptedSnapshot(ctx,helper)
        val pass="Q17-synthetic-backup-only".toCharArray()
        val envelope=snapshot.createEncrypted(pass)
        try{
            q17RouteSave("QA changed plate","qa17-restore-after")
            val current=storage.revision()
            val epoch=storage.readShellStamp().getLong("restoreEpoch")
            assertTrue(current>savedRevision)
            androidx.test.core.app.ActivityScenario.launch(GfV3Q17PlateActivity::class.java).use{s->
                val w=q17RouteWeb(s)
                q17RouteHas(w,"QA changed plate")
                val restored=snapshot.restoreEncrypted(envelope,pass,current)
                assertEquals(savedRevision,restored.revision)
                assertTrue(storage.readShellStamp().getLong("restoreEpoch")>epoch)
                assertEquals(androidx.lifecycle.Lifecycle.State.RESUMED,s.state)
                assertSame("Restoration must not silently replace the active WebView",w,q17RouteWeb(s))
                val restoredDraft=GfV3Q17ReadContext(storage,GfV3Q04NutritionDrafts(helper)).readDraft()
                assertEquals("QA backup plate",restoredDraft.getJSONArray("plate").getJSONObject(0).getString("name"))
                q17RouteHas(w,"QA backup plate")
                assertEquals("false",q17RouteEval(w,"document.getElementById('plannedFoods').textContent.includes('QA changed plate')"))
                assertEquals(savedRevision,storage.revision())
                assertEquals(0,count("v3_events"));assertEquals(0,count("v3_meal_sessions"))
            }
        }finally{pass.fill('\u0000');envelope.fill(0)}
    }

    @Test fun q17ActualPlateWebViewDeniesExternalNavigationAndStorage(){
        q17RouteSave("QA isolated plate","qa17-isolation")
        val rev=storage.revision()
        androidx.test.core.app.ActivityScenario.launch(GfV3Q17PlateActivity::class.java).use{s->
            val w=q17RouteWeb(s)
            q17RouteHas(w,"QA isolated plate")
            s.onActivity{
                val cfg=w.settings
                assertFalse(cfg.domStorageEnabled);assertFalse(cfg.allowFileAccess)
                assertFalse(cfg.allowContentAccess);assertFalse(cfg.allowUniversalAccessFromFileURLs)
                assertTrue(cfg.blockNetworkLoads);assertFalse(cfg.javaScriptCanOpenWindowsAutomatically)
                assertEquals(android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW,cfg.mixedContentMode)
            }
            assertEquals("true",q17RouteEval(w,"(function(){try{localStorage.setItem('qa17','forbidden');return false;}catch(e){return true;}})()"))
            q17RouteEval(w,"(function(){const a=document.createElement('a');a.href='https://q17-test.invalid/';document.body.append(a);a.click();a.remove();return true;})()")
            // Allow one actual poll after attempted navigation, then confirm original content.
            Thread.sleep(2500)
            assertEquals("true",q17RouteEval(w,"location.href==='https://gpv3-q17.local/' && document.getElementById('plannedFoods').textContent.includes('QA isolated plate')"))
            assertEquals("true",q17RouteEval(w,"typeof GPV3V3Bridge==='undefined' && typeof GPV3Q04Drafts==='undefined' && typeof GPV3Q07Native==='undefined'"))
            assertEquals(rev,storage.revision())
            assertEquals(0,count("v3_events"));assertEquals(0,count("v3_meal_sessions"))
        }
    }
'''
methods=["q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile",
"q17ActualPlateReadsRestoredDraftWithoutReplayingWrites",
"q17ActualPlateWebViewDeniesExternalNavigationAndStorage"]
assert old.rstrip().endswith("}") and all(m not in old for m in methods)
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({
"org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":methods[:2]}))
print(json.dumps({"scope":"new lifecycle/restore/isolation tests only","verifiedBaseline":expected,"newTests":methods,"selectedRetryTests":methods[:2],"testSha256":digest(test),"productionFilesChanged":0}))
