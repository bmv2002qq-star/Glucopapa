package org.glukopapa.v3.m00;

import android.database.sqlite.SQLiteDatabase;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Event index only. A trusted native caller must supply the locally authorized profile. */
final class V3JournalIndex {
    private static final int MAX_SCOPE=2000;
    record Event(String id,String type,String status,Instant at,long revision) {}
    static List<Event> read(SQLiteDatabase db,String profile,long revision,Instant from,Instant until) {
        if(db==null || !db.isReadOnly() || db.inTransaction() || profile==null || profile.isBlank()
            || revision<0 || from==null || until==null || !from.isBefore(until))
            throw new IllegalArgumentException("Read-only journal scope required");
        db.beginTransactionReadOnly();
        try {
            try (var meta=db.rawQuery("SELECT api_schema,profile_id,revision FROM v3_meta LIMIT 2",null)){
                if(!meta.moveToFirst() || meta.getInt(0)!=3 || !profile.equals(meta.getString(1))
                    || meta.getLong(2)!=revision || meta.moveToNext())
                    throw new IllegalStateException("Journal scope changed");
            }
            var result=new ArrayList<Event>();
            try (var rows=db.rawQuery(
                "SELECT event_id,event_type,event_status,occurred_at_utc,created_revision FROM v3_events "+
                "WHERE profile_id=? AND created_revision<=? ORDER BY created_revision,event_id LIMIT 2001",
                new String[]{profile,Long.toString(revision)})){
                int scanned=0;
                while(rows.moveToNext()){
                    if(++scanned>MAX_SCOPE)throw new IllegalStateException("Journal window cannot be proven complete");
                    String id=rows.getString(0),type=rows.getString(1),status=rows.getString(2);
                    long atRevision=rows.getLong(4);
                    if(id==null || id.isBlank() || id.length()>128 || atRevision<1 || atRevision>revision)
                        throw new IllegalStateException("Invalid journal identity");
                    var at=Instant.parse(rows.getString(3));
                    if(!at.isBefore(from) && at.isBefore(until))
                        result.add(new Event(id,type,status,at,atRevision));
                }
            }
            result.sort(Comparator.comparing(Event::at).thenComparingLong(Event::revision).thenComparing(Event::id));
            db.setTransactionSuccessful();
            return List.copyOf(result);
        }finally{db.endTransaction();}
    }
}
