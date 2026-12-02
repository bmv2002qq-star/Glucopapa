package org.glukopapa.v3.m00

import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.json.JSONTokener
import java.io.ByteArrayInputStream
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference

/**
 * Android-test-only isolated renderer of a native readback status.
 * Not the approved Q17 layout, not a production route, no write methods,
 * no request arguments from JavaScript, no identity or medical payload.
 */
internal class Q17Qa12OfflineReadbackWeb(
    private val reader: ()->JSONObject
): AutoCloseable {
    companion object {
        const val URL="https://q17-readback.invalid/review"
        private const val BRIDGE="Q17Readback"
        private val unavailable = { JSONObject().put("state","UNAVAILABLE") }
        fun receipt(review: Q17Qa11NativeReview.Review): JSONObject =
            JSONObject().put("state",review.state).also {
                if(review.state=="CONFIRMED") {
                    it.put("revision",review.revision).put("recordVersion",review.version)
                }
            }
        fun association(read: JSONObject?): JSONObject {
            if(read==null)return JSONObject().put("state","UNLINKED")
            return JSONObject().put("state","LINK_CONFIRMED")
                .put("revision",read.getLong("revision"))
                .put("injectionVersion",read.getInt("injectionVersion"))
                .put("mealSessionVersion",read.getInt("mealSessionVersion"))
                .put("mealEventVersion",read.getInt("mealEventVersion"))
        }
        private fun restricted(raw:JSONObject):JSONObject {
            val state=raw.getString("state")
            val numeric=when(state) {
                "CONFIRMED" -> listOf("revision","recordVersion")
                "LINK_CONFIRMED" -> listOf("revision","injectionVersion","mealSessionVersion","mealEventVersion")
                "EMPTY","UNKNOWN","SCOPE_MISMATCH","UNAVAILABLE","UNLINKED" -> emptyList()
                else -> return unavailable()
            }
            val out=JSONObject().put("state",state)
            for(k in numeric) {
                val n=raw.get(k)
                if(n !is Int && n !is Long) return unavailable()
                val v=(n as Number).toLong()
                if(v<0 || k=="revision" && v==0L)return unavailable()
                out.put(k,v)
            }
            return out
        }
        private const val HTML="""<!doctype html><html lang="ru"><head><meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'">
            <title>QA12 — read-only</title></head><body>
            <output id="state">UNAVAILABLE</output><pre id="detail"></pre>
            <button id="refresh" type="button">Обновить статус</button>
            <script>
            'use strict';
            function refresh(){
                let v={state:'UNAVAILABLE'};
                try{const p=JSON.parse(Q17Readback.readState());if(typeof p.state==='string')v=p}catch(_){}
                document.getElementById('state').textContent=v.state;
                document.getElementById('detail').textContent=JSON.stringify(v);
                return v;
            }
            document.getElementById('refresh').onclick=refresh;
            refresh();
            </script></body></html>"""
    }
    private class Bridge(private val read:()->JSONObject) {
        private var active=true
        @Synchronized @JavascriptInterface fun readState():String =
            (if(!active)unavailable() else try { restricted(read()) } catch(_:Exception){ unavailable() }).toString()
        @Synchronized fun revoke(){active=false}
    }
    private val instr=InstrumentationRegistry.getInstrumentation()
    private val bridge=Bridge(reader)
    private val w=AtomicReference<WebView>()
    private var closed=false
    private fun blocked()=WebResourceResponse("text/plain","UTF-8",403,"Forbidden",
        mapOf("Cache-Control" to "no-store"),ByteArrayInputStream(ByteArray(0)))
    init {
        val ready=CountDownLatch(1)
        try {
            instr.runOnMainSync {
                val view=WebView(instr.targetContext)
                w.set(view)
                view.settings.apply {
                    javaScriptEnabled=true
                    domStorageEnabled=false
                    allowFileAccess=false
                    allowContentAccess=false
                    allowFileAccessFromFileURLs=false
                    allowUniversalAccessFromFileURLs=false
                    blockNetworkLoads=true
                    mixedContentMode=WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    javaScriptCanOpenWindowsAutomatically=false
                    setSupportMultipleWindows(false)
                    cacheMode=WebSettings.LOAD_NO_CACHE
                }
                view.webViewClient=object:WebViewClient(){
                    override fun shouldOverrideUrlLoading(view:WebView?,request:WebResourceRequest?)=true
                    override fun shouldInterceptRequest(view:WebView?,request:WebResourceRequest?)=blocked()
                    override fun onPageStarted(view:WebView?,url:String?,favicon:android.graphics.Bitmap?) {
                        if(url!=URL) {
                            bridge.revoke()
                            view?.removeJavascriptInterface(BRIDGE)
                            view?.stopLoading()
                        }
                    }
                    override fun onPageFinished(view:WebView?,url:String?) {
                        if(url==URL)ready.countDown()
                    }
                }
                view.addJavascriptInterface(bridge,BRIDGE)
                view.loadDataWithBaseURL(URL,HTML,"text/html","UTF-8",null)
            }
            check(ready.await(30,TimeUnit.SECONDS)){"QA12_WEBVIEW_LOAD_TIMEOUT"}
        } catch(t:Throwable){close();throw t}
    }
    fun eval(js:String):String {
        check(!closed)
        val result=AtomicReference<String>()
        val done=CountDownLatch(1)
        instr.runOnMainSync{w.get().evaluateJavascript(js){v->result.set(v);done.countDown()}}
        check(done.await(25,TimeUnit.SECONDS)){"QA12_WEBVIEW_JS_TIMEOUT"}
        return result.get()
    }
    fun refresh():JSONObject = JSONObject(JSONTokener(eval("JSON.stringify(refresh())")).nextValue() as String)
    fun displayed():JSONObject = JSONObject(JSONTokener(eval("document.getElementById('detail').textContent")).nextValue() as String)
    fun closedBridgeState():String=JSONObject(bridge.readState()).getString("state")
    fun assertRestrictedSettings():Boolean {
        val ok=AtomicReference(false)
        instr.runOnMainSync {
            val s=w.get().settings
            ok.set(!s.domStorageEnabled && !s.allowFileAccess && !s.allowContentAccess &&
                !s.allowFileAccessFromFileURLs && !s.allowUniversalAccessFromFileURLs && s.blockNetworkLoads &&
                s.mixedContentMode==WebSettings.MIXED_CONTENT_NEVER_ALLOW &&
                !s.javaScriptCanOpenWindowsAutomatically && !s.supportMultipleWindows())
        }
        return ok.get()
    }
    fun exportedMethods():Set<String> = Bridge::class.java.methods.filter{it.isAnnotationPresent(JavascriptInterface::class.java)}.map{it.name}.toSet()
    override fun close(){
        if(closed)return
        closed=true
        bridge.revoke()
        instr.runOnMainSync {
            w.getAndSet(null)?.let { v->
                v.stopLoading();v.removeJavascriptInterface(BRIDGE);v.destroy()
            }
        }
    }
}
