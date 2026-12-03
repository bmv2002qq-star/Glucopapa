package org.glukopapa.v3.m00

import android.content.res.AssetManager
import android.util.JsonReader
import android.util.JsonToken
import org.json.JSONArray
import org.json.JSONObject
import java.io.Reader

/**
 * Single catalog source: the existing packaged Q04 foodsData JSON.
 * Only immutable display metadata is cached in memory. No copy of the food
 * database, no profile cache, no network, no nutrient or dose calculation.
 */
internal class GfV3Q17CatalogReader(private val assets: AssetManager) {
    private data class Food(val id:String,val name:String,val unit:String,val basis:String,val status:String) {
        fun json()=JSONObject().put("id",id).put("name",name).put("unit",unit)
            .put("basis",basis).put("nutritionStatus",status)
    }
    private val catalog by lazy(LazyThreadSafetyMode.SYNCHRONIZED) {
        assets.open("www/q04/nutrition.html").bufferedReader(Charsets.UTF_8).use { source ->
            seekCatalog(source)
            JsonReader(source).use { json ->
                val result=linkedMapOf<String,Food>()
                json.beginArray()
                while(json.hasNext()){
                    val fields=mutableMapOf<String,String>()
                    json.beginObject()
                    while(json.hasNext()){
                        val key=json.nextName()
                        if(key in FIELDS){
                            require(json.peek()==JsonToken.STRING && key !in fields){"Q17_CATALOG_FIELD_INVALID"}
                            fields[key]=json.nextString()
                        }else json.skipValue()
                    }
                    json.endObject()
                    val id=fields.getValue("id")
                    val name=fields.getValue("name")
                    val unit=fields.getValue("unit")
                    val basis=fields.getValue("basis")
                    val status=fields["nutritionStatus"]?.takeIf{it.isNotBlank()}?:"unknown"
                    require(ID.matches(id)&&!id.startsWith("user:")&&name.isNotBlank()){"Q17_CATALOG_ID_INVALID"}
                    require((unit=="г"&&basis=="per_100g")||(unit=="мл"&&basis=="per_100ml")){"Q17_CATALOG_UNIT_INVALID"}
                    require(id !in result && result.size<10000){"Q17_CATALOG_DUPLICATE_OR_LIMIT"}
                    result[id]=Food(id,name,unit,basis,status)
                }
                json.endArray()
                require(result.isNotEmpty()){"Q17_CATALOG_EMPTY"}
                result.toMap()
            }
        }
    }

    /** Return only references used by the current Q04 draft. Unknown IDs stay unresolved. */
    fun readReferenced(draft:JSONObject):JSONArray {
        require(draft.getString("schema")=="GFStorage.Q17DraftHandoff.v1" &&
            draft.getString("source")=="GFStorage_NATIVE" &&
            draft.getString("trustStatus")=="USER_DRAFT_UNVERIFIED"){"Q17_DRAFT_INVALID"}
        val plate=draft.getJSONArray("plate")
        require(plate.length()<=100){"Q17_DRAFT_LIMIT"}
        val ids=linkedSetOf<String>()
        for(i in 0 until plate.length()){
            val item=plate.getJSONObject(i)
            when(item.getString("kind")){
                "catalog"->{
                    val id=item.getString("foodId")
                    require(ID.matches(id)){"Q17_CATALOG_ID_INVALID"}
                    if(!id.startsWith("user:"))ids.add(id)
                }
                "manual"->Unit
                else->error("Q17_DRAFT_KIND_INVALID")
            }
        }
        val result=JSONArray()
        if(ids.isNotEmpty()) for(id in ids)catalog[id]?.let{result.put(it.json())}
        return result
    }

    private fun seekCatalog(source:Reader){
        // The delimiter has no other '<', so a mismatch can restart at '<'.
        // Bound the search to prevent scanning an unrelated document indefinitely.
        var matched=0
        repeat(1_048_576){
            val ch=source.read()
            if(ch<0)error("Q17_CATALOG_NOT_FOUND")
            matched=if(ch==MARKER[matched].code)matched+1 else if(ch==MARKER[0].code)1 else 0
            if(matched==MARKER.length)return
        }
        error("Q17_CATALOG_NOT_FOUND")
    }
    private companion object {
        const val MARKER="<script id=\"foodsData\" type=\"application/json\">"
        val FIELDS=setOf("id","name","unit","basis","nutritionStatus")
        val ID=Regex("[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
    }
}
