#!/usr/bin/env python3
"""Stage read-only rendering assets and one actual WebView test; no route registration."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_display_input.py")],check=True)
assets=root/"app/src/main/assets/www/q17"
assets.mkdir(parents=True,exist_ok=True)
names=("q17-draft-display.js","q17-plate-view.js")
for name in names:
    assert not (assets/name).exists()
    shutil.copyfile(here/name,assets/name)
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
old=test.read_text()
method="q17NativeDraftRendersInRealWebViewWithoutWrites"
addition=r'''
    @Test fun q17NativeDraftRendersInRealWebViewWithoutWrites() {
        val drafts=GfV3Q04NutritionDrafts(helper)
        val context=GfV3Q17ReadContext(storage,drafts)
        val input=GfV3Q17DraftDisplayInput(context,GfV3Q17CatalogReader(ctx.assets))
        val initial=context.readDraft()
        val plate=JSONArray()
            .put(JSONObject().put("kind","catalog").put("foodId","gf:00428").put("amount",120))
            .put(JSONObject().put("kind","manual").put("name","<img onerror=x>")
                .put("carbs",0).put("protein",3).put("fat",4).put("kcal",48))
            .put(JSONObject().put("kind","catalog").put("foodId","___").put("amount",25))
        drafts.save(JSONObject().put("kind","plate").put("value",plate)
            .put("expectedRevision",initial.getLong("revision"))
            .put("expectedRestoreEpoch",initial.getString("restoreEpoch"))
            .put("expectedProfileToken",initial.getString("profileToken"))
            .put("idempotencyKey","qa17-webview-readonly-01").toString())
        val before=storage.revision()
        val native=input.read()
        val projection=ctx.assets.open("www/q17/q17-draft-display.js").bufferedReader().use{it.readText()}
        val renderer=ctx.assets.open("www/q17/q17-plate-view.js").bufferedReader().use{it.readText()}
        val payload=JSONObject.quote(native.toString())
        val js=projection+"\n"+renderer+"\n"+"""
            (function(){
                const data=JSON.parse($payload);
                const good=GFQ17PlateView.renderPlate(document,GFQ17DraftDisplay,data);
                const rows=document.getElementById('plannedFoods');
                const shown=rows.textContent;
                const escaped=rows.querySelector('img')===null;
                const total=document.getElementById('plateTotal').textContent;
                const bad=GFQ17PlateView.renderPlate(document,GFQ17DraftDisplay,Object.assign({},data,{allowWrite:true}));
                return JSON.stringify({good:good,shown:shown,escaped:escaped,total:total,
                    bad:bad,cleared:rows.textContent});
            })();
        """.trimIndent()
        val instr=androidx.test.platform.app.InstrumentationRegistry.getInstrumentation()
        val latch=java.util.concurrent.CountDownLatch(1)
        val received=java.util.concurrent.atomic.AtomicReference<String>()
        val started=java.util.concurrent.atomic.AtomicBoolean(false)
        var web:android.webkit.WebView?=null
        try{
            instr.runOnMainSync {
                val w=android.webkit.WebView(ctx)
                web=w
                w.settings.javaScriptEnabled=true
                w.settings.allowFileAccess=false
                w.settings.allowContentAccess=false
                w.settings.blockNetworkLoads=true
                w.webViewClient=object:android.webkit.WebViewClient(){
                    override fun onPageFinished(view:android.webkit.WebView,url:String){
                        if(started.compareAndSet(false,true)){
                            view.evaluateJavascript(js){ value -> received.set(value);latch.countDown() }
                        }
                    }
                }
                w.loadDataWithBaseURL(null,"<!doctype html><meta charset='utf-8'><div id='plannedFoods'></div><strong id='plateTotal'></strong>","text/html","UTF-8",null)
            }
            assertTrue("WebView callback timeout",latch.await(30,java.util.concurrent.TimeUnit.SECONDS))
            val result=JSONObject(JSONArray("["+received.get()+"]").getString(0))
            assertTrue(result.getJSONObject("good").getBoolean("ok"))
            assertEquals(3,result.getJSONObject("good").getInt("rows"))
            assertEquals(1,result.getJSONObject("good").getInt("unresolved"))
            assertTrue(result.getBoolean("escaped"))
            assertTrue(result.getString("shown").contains("120 мл"))
            assertTrue(result.getString("shown").contains("<img onerror=x>"))
            assertTrue(result.getString("shown").contains("25 (единица неизвестна)"))
            assertEquals("Не рассчитано",result.getString("total"))
            assertFalse(result.getJSONObject("bad").getBoolean("ok"))
            assertEquals("Данные тарелки недоступны",result.getString("cleared"))
        }finally{
            instr.runOnMainSync { web?.destroy() }
        }
        assertEquals(before,storage.revision())
        assertEquals(0,count("v3_events"))
        assertEquals(0,count("v3_meal_sessions"))
    }
'''
assert old.rstrip().endswith("}") and method not in old
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({
    "org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":[method]}))
print(json.dumps({"scope":"isolated WebView test using actual native draft; no production navigation binding","newScenario":method,"assets":{name:hashlib.sha256((assets/name).read_bytes()).hexdigest() for name in names},"newWriterGrants":0}))
