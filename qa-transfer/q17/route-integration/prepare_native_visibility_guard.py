#!/usr/bin/env python3
"""Add Android-owned visibility guard to the real Q17 read-only screen.
The fallback does not depend on the WebView renderer or its JS callbacks.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_route_lifecycle.py")],check=True)
activity=root/"app/src/main/java/org/glukopapa/v3/m00/GfV3Q17PlateActivity.kt"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(activity)=="596b4ef6e0bafb4560b99991c822b372a0705bb8254dbdf3877b95dd3288776c"
def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
s=activity.read_text()
s=replace(s,"    private var busy=false",'''    private var busy=false
    private var cover:android.widget.TextView?=null
    private var requestId=0L
    private var presentationId=0L

    // Keep the renderer attached (it may need to recover), but cover the full
    // content and exclude it from accessibility until a fresh render is acknowledged.
    private fun conceal(w:WebView){
        presentationId++
        w.importantForAccessibility=android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        cover?.visibility=android.view.View.VISIBLE
    }
    private fun reveal(w:WebView){
        val shown=++presentationId
        w.importantForAccessibility=android.view.View.IMPORTANT_FOR_ACCESSIBILITY_AUTO
        cover?.visibility=android.view.View.GONE
        // This deadline belongs to Android, not to the JS event loop.
        ui.postDelayed({
            if(view===w&&presentationId==shown)conceal(w)
        },6000)
    }''')
s=replace(s,'''        val token=generation
        busy=true''','''        val token=generation
        val id=++requestId
        busy=true''')
s=replace(s,'''                if(view!==w||generation!=token||!ready||w.url!=url)return@post
                busy=false
                val js=if(raw==null)"if(typeof GPQ17Clear==='function')GPQ17Clear()"
                    else "if(typeof GPQ17Apply==='function')GPQ17Apply("+JSONObject.quote(raw)+")"
                w.evaluateJavascript(js,null)''','''                if(view!==w||generation!=token||requestId!=id||!ready||w.url!=url)return@post
                if(raw==null){
                    conceal(w)
                    busy=false
                    w.evaluateJavascript("if(typeof GPQ17Clear==='function')GPQ17Clear()",null)
                    return@post
                }
                val js="(function(){return typeof GPQ17Apply==='function' && GPQ17Apply("+JSONObject.quote(raw)+")===true;})()"
                // An acknowledgement from an earlier read, generation or route
                // must never reveal the screen after a failure or navigation.
                ui.postDelayed({
                    if(view===w&&generation==token&&requestId==id&&busy){
                        requestId++;busy=false;conceal(w)
                    }
                },2000)
                w.evaluateJavascript(js){ack->
                    if(view!==w||generation!=token||requestId!=id||!ready||w.url!=url)return@evaluateJavascript
                    busy=false
                    if(ack=="true")reveal(w) else conceal(w)
                }''')
s=replace(s,'''                if(view===v){generation++;ready=false;busy=false}''','''                if(view===v){generation++;ready=false;busy=false;conceal(w)}''')
s=replace(s,'''        view=w;setContentView(w);w.loadUrl(url)''','''        view=w;setContentView(w)
        val status=android.widget.TextView(this).apply{
            tag="q17-native-unavailable"
            text="Данные недоступны"
            textSize=18f
            gravity=android.view.Gravity.CENTER
            setTextColor(android.graphics.Color.BLACK)
            setBackgroundColor(android.graphics.Color.WHITE)
            isClickable=true
            isFocusable=true
            importantForAccessibility=android.view.View.IMPORTANT_FOR_ACCESSIBILITY_YES
        }
        cover=status
        addContentView(status,android.view.ViewGroup.LayoutParams(
            android.view.ViewGroup.LayoutParams.MATCH_PARENT,android.view.ViewGroup.LayoutParams.MATCH_PARENT))
        conceal(w)
        w.loadUrl(url)''')
s=replace(s,'''        val w=view;view=null
        w?.let{it.stopLoading();(it.parent as? android.view.ViewGroup)?.removeView(it);it.destroy()}''','''        val w=view;view=null
        requestId++;presentationId++
        cover?.let{(it.parent as? android.view.ViewGroup)?.removeView(it)}
        cover=null
        w?.let{it.stopLoading();(it.parent as? android.view.ViewGroup)?.removeView(it);it.destroy()}''')
activity.write_text(s)
t=test.read_text()
# The failure acceptance is now a native UI assertion, not an assertion of
# renderer responsiveness. The WebView may remain unresponsive; it must be covered.
t=replace(t,'''            q17RouteWait(second,"document.getElementById('readStatus').textContent==='Данные недоступны' && document.getElementById('plannedFoods').textContent.trim()===''")''','''            var blocked=false
            repeat(40){
                s.onActivity{a->
                    val container=a.findViewById<android.view.ViewGroup>(android.R.id.content)
                    val status=container.findViewWithTag<android.widget.TextView>("q17-native-unavailable")
                    blocked=status!=null && status.isShown && status.text.toString()=="Данные недоступны" &&
                        status.isClickable && status.width>=second.width && status.height>=second.height &&
                        second.importantForAccessibility==android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
                }
                if(!blocked)Thread.sleep(250)
            }
            assertTrue("Unavailable profile must hide the whole previous plate independently of JS",blocked)''')
# Ensure the happy paths actually reach the revealed state; DOM alone is insufficient.
t=replace(t,'''            assertEquals("false",q17RouteEval(second,"document.getElementById('plannedFoods').textContent.includes('QA before pause')"))''','''            assertEquals("false",q17RouteEval(second,"document.getElementById('plannedFoods').textContent.includes('QA before pause')"))
            q17AwaitNativeReveal(s,second)''')
t=replace(t,'''                q17RouteHas(w,"QA backup plate")''','''                q17RouteHas(w,"QA backup plate")
                q17AwaitNativeReveal(s,w)''')
anchor='''    @Test fun q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile(){'''
t=replace(t,anchor,'''    private fun q17AwaitNativeReveal(s:androidx.test.core.app.ActivityScenario<GfV3Q17PlateActivity>,w:android.webkit.WebView){
        repeat(40){
            var shown=false
            s.onActivity{a->
                val cover=a.findViewById<android.view.ViewGroup>(android.R.id.content)
                    .findViewWithTag<android.widget.TextView>("q17-native-unavailable")
                shown=cover?.visibility==android.view.View.GONE &&
                    w.importantForAccessibility==android.view.View.IMPORTANT_FOR_ACCESSIBILITY_AUTO
            }
            if(shown)return
            Thread.sleep(250)
        }
        fail("Native screen never acknowledged a valid render")
    }

'''+anchor)
# Preserve previous isolation and restored-data assertions; re-run all four
# route tests because production visibility handling changed.
test.write_text(t)
methods=[
"q17ActualQ04RouteDisplaysAndRefreshesNativeDraft",
"q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile",
"q17ActualPlateReadsRestoredDraftWithoutReplayingWrites",
"q17ActualPlateWebViewDeniesExternalNavigationAndStorage"]
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({
"org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":methods}))
print(json.dumps({"scope":"native visibility guard, no clinical actions or new grants",
"activitySha256":digest(activity),"testSha256":digest(test),"selected":methods}))
