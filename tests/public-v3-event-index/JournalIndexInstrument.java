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
