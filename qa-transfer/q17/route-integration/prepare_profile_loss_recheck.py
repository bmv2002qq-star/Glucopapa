#!/usr/bin/env python3
"""Retest profile loss against the currently attached Android view.
Keep application source identical. Preserve a bounded trace of actual UI state.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parents[2]
root=repo/"qa-android"
subprocess.run([sys.executable,str(here/"prepare_restore_active_view.py")],check=True)
activity=root/"app/src/main/java/org/glukopapa/v3/m00/GfV3Q17PlateActivity.kt"
test=root/"app/src/androidTest/java/org/glukopapa/v3/m00/Q17FactLinkInstrumentedTest.kt"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(activity)=="bf8e0a99c45b42866beec0dae35e9b9fc7e125ddbaa1565b03356102aac3f322"
old=test.read_text()
anchor='''            var blocked=false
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
            assertTrue("Unavailable profile must hide the whole previous plate independently of JS",blocked)'''
new='''            assertTrue("Native profile must actually be absent",storage.readShellStamp().isNull("profileId"))
            assertTrue("Authoritative native draft read must reject missing profile",
                runCatching{GfV3Q17ReadContext(storage,GfV3Q04NutritionDrafts(helper)).readDraft()}.isFailure)
            // Lifecycle transitions may recreate the view. Check the CURRENT
            // attached view and cover on every sample, including accessibility.
            val observations=mutableListOf<String>()
            val deadline=android.os.SystemClock.elapsedRealtime()+10000
            var blocked=false
            fun sample():Boolean{
                var ok=false
                s.onActivity{a->
                    val container=a.findViewById<android.view.ViewGroup>(android.R.id.content)
                    val active=container.getChildAt(0) as? android.webkit.WebView
                    val status=container.findViewWithTag<android.widget.TextView>("q17-native-unavailable")
                    val webRect=android.graphics.Rect()
                    val coverRect=android.graphics.Rect()
                    val covers=active!=null && status!=null &&
                        active.getGlobalVisibleRect(webRect) && status.getGlobalVisibleRect(coverRect) &&
                        coverRect.contains(webRect)
                    ok=active!=null && active.isAttachedToWindow && status!=null &&
                        status.isAttachedToWindow && status.isShown && status.text.toString()=="Данные недоступны" &&
                        status.isClickable && covers &&
                        active.importantForAccessibility==android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS &&
                        container.indexOfChild(status)>container.indexOfChild(active)
                    if(observations.size<70)observations.add("active="+System.identityHashCode(active)+
                        ",original="+(active===second)+",cover="+status?.visibility+",shown="+status?.isShown+
                        ",webRect="+webRect+",coverRect="+coverRect+",access="+active?.importantForAccessibility+
                        ",attached="+active?.isAttachedToWindow+",ok="+ok)
                }
                return ok
            }
            while(!blocked && android.os.SystemClock.elapsedRealtime()<deadline){
                blocked=sample()
                if(!blocked)Thread.sleep(250)
            }
            assertTrue("Unavailable profile must hide current plate independently of JS: "+observations.joinToString(" | "),blocked)
            // Do not pass based on a transient covered frame: stay covered
            // across two native refresh intervals while no profile exists.
            repeat(18){
                Thread.sleep(250)
                assertTrue("Missing profile cover must persist: "+observations.takeLast(5).joinToString(" | "),sample())
            }
            assertTrue(storage.readShellStamp().isNull("profileId"))'''
assert old.count(anchor)==1
test.write_text(old.replace(anchor,new,1))
methods=["q17ActualQ04RouteDisplaysAndRefreshesNativeDraft","q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile","q17ActualPlateReadsRestoredDraftWithoutReplayingWrites","q17ActualPlateWebViewDeniesExternalNavigationAndStorage"]
(repo/"qa-transfer/q17/integration/tests.json").write_text(json.dumps({"org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest":methods}))
print(json.dumps({"scope":"current attached native cover with authoritative missing-profile evidence and sustained concealment","appActivitySha256":digest(activity),"testSha256":digest(test),"selected":methods}))
