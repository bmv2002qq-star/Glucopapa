#!/usr/bin/env python3
"""Stage isolated Q17 read-only plate route on the verified QA tree; never merge."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_plate_webview.py")],check=True)
main=root/"app/src/main"
kt=main/"java/org/glukopapa/v3/m00"
assets=main/"assets/www/q17"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def replace_exact(p,sha,old,new):
    assert digest(p)==sha,(p,"baseline changed")
    s=p.read_text()
    assert s.count(old)==1,(p,"anchor")
    p.write_text(s.replace(old,new,1))
def new_file(p,s):
    assert not p.exists(),p
    p.write_text(s)
ref=here/"reference/Q17-GFMealCalc-v0.3.8.html"
assert digest(ref)=="87f07c0df2e6e7a4c17c80cadaa61385b39df5950ec27a2cc90d493c5e557174"
css=re.search(r"<style>(.*?)</style>",ref.read_text(),re.S).group(1)
# Keep only the approved styling; never copy the synthetic DOM, script, controls or values.
new_file(assets/"plate.html",'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ГлюкоПапа · Моя тарелка</title><style>'''+css+'''</style></head><body><main>
<header><div><div class="eyebrow">ГлюкоПапа V3 · Q17</div><h1>Моя тарелка</h1></div></header>
<section class="card" id="plateCard"><div class="cardhead"><h2>Состав тарелки</h2></div>
<p class="hint">Черновик из справочника питания. Не подтверждает факт приёма пищи.</p>
<p id="readStatus" role="status" aria-live="polite">Данные недоступны</p>
<div id="plannedFoods"></div><div class="row"><span>Всего запланировано</span><strong id="plateTotal">Не рассчитано</strong></div>
</section></main><script src="/q17-draft-display.js"></script><script src="/q17-plate-view.js"></script><script src="/plate-route.js"></script></body></html>''')
new_file(assets/"plate-route.js",'''(function(){
"use strict";
const status=document.getElementById("readStatus");
let expiry=null;
function clear(){
  if(expiry!==null)clearTimeout(expiry);
  expiry=null;
  document.getElementById("plannedFoods").replaceChildren();
  document.getElementById("plateTotal").textContent="Не рассчитано";
  status.textContent="Данные недоступны";
}
window.GPQ17Clear=clear;
window.GPQ17Apply=function(raw){
  clear();
  try{
    const input=JSON.parse(raw);
    const projected=GFQ17DraftDisplay.projectInput(input);
    const result=GFQ17PlateView.renderPlate(document,GFQ17DraftDisplay,input);
    if(!result.ok)throw Error("render");
    const rows=document.getElementById("plannedFoods").querySelectorAll(".foodedit");
    if(rows.length!==projected.rows.length)throw Error("rows");
    projected.rows.forEach((row,i)=>{
      if(row.kind!=="manual")return;
      const label=document.createElement("p");
      const d=row.declaredTotals;
      label.textContent="Введено: У "+d.carbs+" г, Б "+d.protein+" г, Ж "+d.fat+" г, "+d.kcal+" ккал";
      rows[i].append(label);
    });
    status.textContent="Черновик · "+result.rows+" поз.";
    expiry=setTimeout(clear,6000);
    return true;
  }catch(_){clear();return false;}
};
window.addEventListener("pagehide",clear);
document.addEventListener("visibilitychange",()=>{if(document.hidden)clear();});
})();''')
new_file(kt/"GfV3Q17PlateActivity.kt",'''package org.glukopapa.v3.m00

import android.app.Activity
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.util.concurrent.Executors

/** Isolated native-push read-only plate route. No JavaScript bridge, no writer grants. */
class GfV3Q17PlateActivity:Activity(){
    private val ui=Handler(Looper.getMainLooper())
    private val worker=Executors.newSingleThreadExecutor()
    // Immutable packaged metadata only; no cache of drafts, profiles or DB handles.
    private val catalog by lazy { GfV3Q17CatalogReader(assets) }
    private val catalogJson by lazy { assets.open("db/module_catalog_v1.json").bufferedReader().use{it.readText()} }
    private val grantsJson by lazy { assets.open("db/writer_grants_v0.12.json").bufferedReader().use{it.readText()} }
    private var view:WebView?=null
    private var generation=0L
    private var ready=false
    private var busy=false
    private val origin="https://gpv3-q17.local"
    private val url=origin+"/"
    private val tick=object:Runnable{
        override fun run(){
            val w=view?:return
            if(ready&&!busy&&w.url==url)read(w)
            ui.postDelayed(this,2000)
        }
    }
    private fun read(w:WebView){
        val token=generation
        busy=true
        worker.execute{
            val raw=try{
                val h=GfDbHelper(applicationContext)
                try{
                    val s=GfV3Storage(h,catalogJson,grantsJson,false)
                    GfV3Q17DraftDisplayInput(GfV3Q17ReadContext(s,GfV3Q04NutritionDrafts(h)),
                        catalog).read().toString()
                }finally{h.close()}
            }catch(_:Exception){null}
            ui.post{
                if(view!==w||generation!=token||!ready||w.url!=url)return@post
                busy=false
                val js=if(raw==null)"if(typeof GPQ17Clear==='function')GPQ17Clear()"
                    else "if(typeof GPQ17Apply==='function')GPQ17Apply("+JSONObject.quote(raw)+")"
                w.evaluateJavascript(js,null)
            }
        }
    }
    override fun onResume(){
        super.onResume()
        generation++;ready=false;busy=false
        val w=WebView(this)
        w.settings.apply{
            javaScriptEnabled=true;domStorageEnabled=false;allowFileAccess=false;allowContentAccess=false
            allowFileAccessFromFileURLs=false;allowUniversalAccessFromFileURLs=false
            blockNetworkLoads=true;mixedContentMode=WebSettings.MIXED_CONTENT_NEVER_ALLOW
            javaScriptCanOpenWindowsAutomatically=false;setSupportMultipleWindows(false)
        }
        w.webViewClient=object:WebViewClient(){
            override fun shouldOverrideUrlLoading(view:WebView?,request:WebResourceRequest?):Boolean=true
            override fun onPageStarted(v:WebView?,u:String?,icon:android.graphics.Bitmap?){
                if(view===v){generation++;ready=false;busy=false}
            }
            override fun onPageFinished(v:WebView?,u:String?){
                if(view===v&&u==url&&w.url==url){ready=true;if(!busy)read(w)}
            }
            override fun shouldInterceptRequest(v:WebView?,r:WebResourceRequest?):WebResourceResponse{
                val key=r?.url?.toString()
                val path=if(r?.method=="GET"){
                    if(r.isForMainFrame&&key==url)"plate.html"
                    else if(!r.isForMainFrame)when(key){
                        origin+"/q17-draft-display.js"->"q17-draft-display.js"
                        origin+"/q17-plate-view.js"->"q17-plate-view.js"
                        origin+"/plate-route.js"->"plate-route.js"
                        else->null
                    }else null
                }else null
                if(path!=null){
                    val mime=if(path.endsWith(".html"))"text/html" else "application/javascript"
                    return WebResourceResponse(mime,"UTF-8",200,"OK",mapOf(
                        "Cache-Control" to "no-store",
                        "Content-Security-Policy" to "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; frame-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'"
                    ),assets.open("www/q17/"+path))
                }
                return WebResourceResponse("text/plain","UTF-8",403,"Forbidden",emptyMap(),ByteArrayInputStream(ByteArray(0)))
            }
        }
        view=w;setContentView(w);w.loadUrl(url)
        ui.removeCallbacks(tick);ui.postDelayed(tick,2000)
    }
    override fun onPause(){
        generation++;ready=false;busy=false;ui.removeCallbacks(tick)
        val w=view;view=null
        w?.let{it.stopLoading();(it.parent as? android.view.ViewGroup)?.removeView(it);it.destroy()}
        super.onPause()
    }
    override fun onDestroy(){
        worker.shutdownNow()
        super.onDestroy()
    }
}
''')
replace_exact(kt/"MainActivity.kt","b789bc62bc6bd013f77bcea0beb69416f933d123131124089df95ff64a5897dd",
'''                    val q12=GfV3Q12RoutePolicy.target''',
'''                    if(request?.isForMainFrame==true&&request.method=="GET"&&request.url.toString()=="https://appassets.androidplatform.net/q17/plate.html"){
                        if(view?.url=="https://appassets.androidplatform.net/q04/nutrition.html"&&activityResumed&&!isFinishing&&!isDestroyed&&scopedOwnerDialog==null)
                            startActivity(android.content.Intent(this@MainActivity,GfV3Q17PlateActivity::class.java))
                        return true
                    }
                    val q12=GfV3Q12RoutePolicy.target''')
replace_exact(main/"AndroidManifest.xml","cae7e28b969a5d3156be20cfbea24573d4db7822c830fce3af271a0666ac4b25",
'''        <activity android:name=".GfV3Q14Activity"''',
'''        <activity android:name=".GfV3Q17PlateActivity" android:exported="false" android:configChanges="orientation|screenSize"/>
        <activity android:name=".GfV3Q14Activity"''')
replace_exact(main/"assets/www/q04/nutrition.html","72dfb13418e6af928c596960d050d916fec94628e4d9caad6981ee3dbd71c075",
'''<div class="plate-actions"><button class="btn plate-calc"''',
'''<a href="/q17/plate.html" class="btn alt" id="openQ17Plate">Просмотреть тарелку</a>
<div class="plate-actions"><button class="btn plate-calc"''')
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
old=test.read_text()
method="q17ActualQ04RouteDisplaysAndRefreshesNativeDraft"
addition=r'''
    @Test fun q17ActualQ04RouteDisplaysAndRefreshesNativeDraft(){
        val drafts=GfV3Q04NutritionDrafts(helper)
        val context=GfV3Q17ReadContext(storage,drafts)
        fun save(items:JSONArray,key:String){
            val stamp=context.readDraft()
            drafts.save(JSONObject().put("kind","plate").put("value",items)
                .put("expectedRevision",stamp.getLong("revision"))
                .put("expectedRestoreEpoch",stamp.getString("restoreEpoch"))
                .put("expectedProfileToken",stamp.getString("profileToken"))
                .put("idempotencyKey",key).toString())
        }
        save(JSONArray().put(JSONObject().put("kind","catalog").put("foodId","gf:00428").put("amount",120))
            .put(JSONObject().put("kind","manual").put("name","Manual QA").put("carbs",0)
                .put("protein",3).put("fat",4).put("kcal",48)),"qa17-actual-route-initial")
        val instr=androidx.test.platform.app.InstrumentationRegistry.getInstrumentation()
        fun web(a:android.app.Activity):android.webkit.WebView{
            val ref=java.util.concurrent.atomic.AtomicReference<android.webkit.WebView>()
            instr.runOnMainSync{ref.set(a.findViewById<android.view.ViewGroup>(android.R.id.content).getChildAt(0) as android.webkit.WebView)}
            return ref.get()
        }
        fun eval(w:android.webkit.WebView,js:String):String{
            val latch=java.util.concurrent.CountDownLatch(1)
            val ref=java.util.concurrent.atomic.AtomicReference<String>()
            instr.runOnMainSync{w.evaluateJavascript(js){v->ref.set(v);latch.countDown()}}
            assertTrue(latch.await(20,java.util.concurrent.TimeUnit.SECONDS))
            return ref.get()
        }
        fun waitFor(w:android.webkit.WebView,js:String){
            repeat(80){if(eval(w,js)=="true")return;Thread.sleep(250)}
            fail("Q17 route condition: "+js)
        }
        var shell:MainActivity?=null
        var route:android.app.Activity?=null
        try{
            val a=instr.startActivitySync(android.content.Intent(ctx,MainActivity::class.java)
                .addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)) as MainActivity
            shell=a
            val sw=web(a)
            waitFor(sw,"document.readyState==='complete' && !!document.querySelector('a[href=\"/q04/nutrition.html\"]')")
            eval(sw,"document.querySelector('[data-screen=food]').click();document.querySelector('a[href=\"/q04/nutrition.html\"]').click();true")
            waitFor(sw,"location.pathname==='/q04/nutrition.html' && document.readyState==='complete' && typeof document.getElementById('goPlate')?.onclick==='function' && !!document.getElementById('openQ17Plate')")
            assertEquals("true",eval(sw,"document.getElementById('goPlate').click();true"))
            waitFor(sw,"document.getElementById('openQ17Plate').getClientRects().length>0")
            val before=storage.revision()
            val monitor=instr.addMonitor(GfV3Q17PlateActivity::class.java.name,null,false)
            val b=try{
                eval(sw,"document.getElementById('openQ17Plate').click();true")
                instr.waitForMonitorWithTimeout(monitor,20000)?:error("Q17 route not opened")
            }finally{instr.removeMonitor(monitor)}
            route=b
            instr.waitForIdleSync()
            assertFalse(ctx.packageManager.getActivityInfo(android.content.ComponentName(ctx,GfV3Q17PlateActivity::class.java),0).exported)
            val w=web(b)
            waitFor(w,"location.origin==='https://gpv3-q17.local' && document.getElementById('plannedFoods').textContent.includes('120 мл') && document.getElementById('plannedFoods').textContent.includes('У 0 г, Б 3 г, Ж 4 г, 48 ккал')")
            assertEquals("true",eval(w,"typeof GPV3V3Bridge==='undefined' && typeof GPV3Q04Drafts==='undefined' && typeof GPV3Q07Native==='undefined' && document.querySelectorAll('input,button').length===0"))
            assertEquals(before,storage.revision())
            save(JSONArray(),"qa17-actual-route-clear")
            val cleared=storage.revision()
            waitFor(w,"document.getElementById('plannedFoods').textContent.includes('Тарелка пуста')")
            assertEquals(cleared,storage.revision())
            assertEquals(0,count("v3_events"))
            assertEquals(0,count("v3_meal_sessions"))
        }finally{
            route?.let{GfV3QaActivityLifecycle.finishAndAwait(instr,it)}
            shell?.let{GfV3QaActivityLifecycle.finishAndAwait(instr,it)}
        }
    }
'''
assert old.rstrip().endswith("}") and method not in old
test.write_text(old.rstrip()[:-1]+addition+"\n}\n")
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({
    "org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":[method]}))
print(json.dumps({"scope":"actual isolated read-only plate route QA candidate; not full Q17 workflow",
    "scenario":method,"newWriterGrants":0,"files":{str(p.relative_to(root)):digest(p) for p in [
    kt/"MainActivity.kt",kt/"GfV3Q17PlateActivity.kt",main/"AndroidManifest.xml",
    main/"assets/www/q04/nutrition.html",assets/"plate.html",assets/"plate-route.js",test]}}))
