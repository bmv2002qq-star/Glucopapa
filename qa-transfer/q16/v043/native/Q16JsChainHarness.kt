package org.glukopapa.v3.m00

import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.json.JSONTokener
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference

/** Instrumentation-only WebView harness. No public bridge, database or write access. */
internal object Q16JsChainHarness {
    fun evaluate(completion: JSONObject, normalized: JSONObject): JSONObject {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val names = listOf("Q16Arithmetic", "Q16Observations", "Q16Module")
        val snapshot = JSONObject()
        for (k in listOf("profileId","revision","inputRevision","epoch","permissionGeneration",
            "timeZone","sessionId","fromIso","asOfIso","meals","corrections")) {
            snapshot.put(k, normalized.get(k))
        }
        val js = buildString {
            append("(function(){const cache=Object.create(null);const require=n=>{if(!Object.prototype.hasOwnProperty.call(cache,n))throw new Error('Q16_UNKNOWN_MODULE');return cache[n];};")
            for (name in names) {
                val code = instrumentation.context.assets.open("q16/$name.cjs").bufferedReader().use { it.readText() }
                append("{const module={exports:{}};(function(module,require){\n")
                append(code)
                append("\n})(module,require);cache['./$name.cjs']=module.exports;}")
            }
            append("return JSON.stringify(require('./Q16Module.cjs').evaluate(JSON.parse(")
            append(JSONObject.quote(completion.toString()))
            append("),JSON.parse(")
            append(JSONObject.quote(snapshot.toString()))
            append(")));})()")
        }
        val view = AtomicReference<WebView>()
        val result = AtomicReference<String>()
        val done = CountDownLatch(1)
        try {
            instrumentation.runOnMainSync {
                val w = WebView(instrumentation.targetContext)
                view.set(w)
                w.settings.javaScriptEnabled = true
                w.settings.allowFileAccess = false
                w.settings.allowContentAccess = false
                w.settings.blockNetworkLoads = true
                w.webViewClient = object : WebViewClient() {
                    override fun onPageFinished(v: WebView, url: String) {
                        v.evaluateJavascript(js) { value -> result.set(value); done.countDown() }
                    }
                }
                w.loadDataWithBaseURL(null, "<html><body></body></html>", "text/html", "UTF-8", null)
            }
            check(done.await(20, TimeUnit.SECONDS)) { "Q16_JS_TIMEOUT" }
            return JSONObject(JSONTokener(result.get()).nextValue() as String)
        } finally {
            instrumentation.runOnMainSync { view.get()?.destroy() }
        }
    }
}
