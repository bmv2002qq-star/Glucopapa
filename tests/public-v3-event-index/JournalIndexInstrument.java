package org.glukopapa.v3.m00;

import android.app.Activity;
import android.app.Instrumentation;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.time.Instant;
import java.util.List;

public final class JournalIndexInstrument extends Instrumentation {
    @Override public void onCreate(Bundle args){super.onCreate(args);start();}
    private static void want(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
    private static void seed(SQLiteDatabase db,String id,String profile,String time,int revision){
        db.execSQL("INSERT INTO v3_events VALUES(?,?,?,?,?,?,?,?,?)",
            new Object[]{id,profile,"other","recorded",time,"{\"note\":\"SYNTHETIC-NOT-AN-INDEX-FIELD\"}",
                "fixture",id+"-request",revision});
    }
    private static void reject(Runnable action){
        try{action.run();}
        catch(IllegalArgumentException|IllegalStateException expected){return;}
        throw new AssertionError("Unexpected journal scope acceptance");
    }
    private static final String JOURNAL_URL="https://appassets.androidplatform.net/v3-journal/index.html";
    private void proveWebView(List<V3JournalIndex.Event> rows) throws Exception {
        var context=getTargetContext();
        String template;
        try (var asset=context.getAssets().open("journal-index.html")){
            template=new String(asset.readAllBytes(),StandardCharsets.UTF_8);
        }
        want(template.indexOf("<!--rows-->")>=0 && template.indexOf("<!--rows-->")==template.lastIndexOf("<!--rows-->"),
            "Bundled journal template is missing its sole row slot");
        var list=new StringBuilder();
        for(var row:rows){
            list.append("<li>").append(android.text.TextUtils.htmlEncode(row.id())).append("</li>");
        }
        var page=template.replace("<!--rows-->",list).getBytes(StandardCharsets.UTF_8);
        var result=new java.util.concurrent.CompletableFuture<String>();
        var hold=new java.util.concurrent.atomic.AtomicReference<android.webkit.WebView>();
        runOnMainSync(()->{
            var view=new android.webkit.WebView(context);
            hold.set(view);
            view.getSettings().setJavaScriptEnabled(true); // Only instrumentation reads the DOM. The template disallows scripts.
            view.getSettings().setAllowFileAccess(false);
            view.getSettings().setAllowContentAccess(false);
            view.getSettings().setBlockNetworkLoads(true);
            view.setWebViewClient(new android.webkit.WebViewClient(){
                @Override public boolean shouldOverrideUrlLoading(android.webkit.WebView w, android.webkit.WebResourceRequest request){
                    return true;
                }
                @Override public android.webkit.WebResourceResponse shouldInterceptRequest(android.webkit.WebView w, android.webkit.WebResourceRequest request){
                    if(request.isForMainFrame() && "GET".equals(request.getMethod()) && JOURNAL_URL.equals(request.getUrl().toString()))
                        return new android.webkit.WebResourceResponse("text/html","UTF-8",new java.io.ByteArrayInputStream(page));
                    return new android.webkit.WebResourceResponse("text/plain","UTF-8",403,"Forbidden",
                        java.util.Map.of(),new java.io.ByteArrayInputStream(new byte[0]));
                }
                @Override public void onPageFinished(android.webkit.WebView w,String url){
                    if(!JOURNAL_URL.equals(url))return;
                    w.evaluateJavascript("({origin:window.origin, ids:Array.from(document.querySelectorAll('#events li'),x=>x.textContent), payload:document.body.textContent.includes('SYNTHETIC-NOT-AN-INDEX-FIELD')})",
                        value->result.complete(value));
                }
            });
            view.loadUrl(JOURNAL_URL);
        });
        try {
            var state=new org.json.JSONObject(result.get(25,java.util.concurrent.TimeUnit.SECONDS));
            want("https://appassets.androidplatform.net".equals(state.getString("origin")),"Wrong journal origin");
            want("[\"at-start\",\"inside\"]".equals(state.getJSONArray("ids").toString()),"Wrong rendered journal rows");
            want(!state.getBoolean("payload"),"Journal payload leaked into WebView");
        }finally {
            runOnMainSync(()->{var view=hold.get();if(view!=null)view.destroy();});
        }
    }
    @Override public void onStart(){
        var out=new Bundle();
        try{
            var c=getTargetContext();
            want(android.os.Build.VERSION.SDK_INT==36 && "ranchu".equals(android.os.Build.HARDWARE),"Disposable Android16 required");
            var file=Files.createTempFile(c.getCacheDir().toPath(),"v3-index-", ".db");
            try{
                try(var db=SQLiteDatabase.openDatabase(file.toString(),null,SQLiteDatabase.OPEN_READWRITE)){
                    try(var asset=c.getAssets().open("v3-event-index.sql")){
                        var sql=new String(asset.readAllBytes(),StandardCharsets.UTF_8);
                        for(String part:sql.replaceAll("(?m)^--[^\\n]*", "").split(";")){
                            if(!part.isBlank())db.execSQL(part.trim());
                        }
                    }
                    db.execSQL("UPDATE v3_meta SET profile_id=?,timezone=?,revision=6 WHERE id=1",new Object[]{"fixture-owner","UTC"});
                    seed(db,"at-end","fixture-owner","2026-01-02T00:00:00Z",4);
                    seed(db,"inside","fixture-owner","2026-01-01T12:00:00.125Z",3);
                    seed(db,"at-start","fixture-owner","2026-01-01T00:00:00Z",2);
                    seed(db,"earlier","fixture-owner","2025-12-31T23:59:59.999Z",1);
                    seed(db,"foreign","fixture-foreign","2026-01-01T06:00:00Z",5);
                    seed(db,"future-revision","fixture-owner","2026-01-01T07:00:00Z",7);
                    var from=Instant.parse("2026-01-01T00:00:00Z");
                    reject(()->V3JournalIndex.read(db,"fixture-owner",6,from,from.plusSeconds(86400)));
                }
                var before=Files.readAllBytes(file);
                var from=Instant.parse("2026-01-01T00:00:00Z");var until=from.plusSeconds(86400);
                for(int pass=0;pass<2;pass++){
                    try(var db=SQLiteDatabase.openDatabase(file.toString(),null,SQLiteDatabase.OPEN_READONLY)){
                        var rows=V3JournalIndex.read(db,"fixture-owner",6,from,until);
                        want(rows.stream().map(V3JournalIndex.Event::id).toList().equals(List.of("at-start","inside")),
                            "Only the two expected native records are admitted");
                        want(!rows.toString().contains("SYNTHETIC-NOT-AN-INDEX-FIELD"),"Payload disclosed");
                        if(pass==0)proveWebView(rows);
                        reject(()->V3JournalIndex.read(db,"fixture-foreign",6,from,until));
                        reject(()->V3JournalIndex.read(db,"fixture-owner",5,from,until));
                    }
                }
                want(java.util.Arrays.equals(before,Files.readAllBytes(file)),"Read-only event index modified the journal file");
            }finally{Files.deleteIfExists(file);}
            out.putString("v3_index","PASS");
            finish(Activity.RESULT_OK,out);
        }catch(Exception|AssertionError fail){
            out.putString("problem",android.util.Log.getStackTraceString(fail));finish(Activity.RESULT_CANCELED,out);
        }
    }
}
