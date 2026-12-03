package org.glukopapa.v3.m00

import org.json.JSONObject

/**
 * Read-side composition for the approved Q17 screen.
 * Only a detached Q04 draft and matching immutable reference metadata.
 * Does not confirm consumption, calculate treatment, or persist a second plate.
 */
internal class GfV3Q17DraftDisplayInput(
    private val context:GfV3Q17ReadContext,
    private val catalog:GfV3Q17CatalogReader
){
    fun read():JSONObject {
        val first=context.readDraft()
        val references=catalog.readReferenced(first)
        // The catalog scan can take time. Re-read the authoritative draft afterwards;
        // equality includes its profile token, revision, restore epoch and exact items.
        val current=context.readDraft()
        check(first.toString()==current.toString()){"Q17_DRAFT_CONTEXT_CHANGED"}
        return JSONObject().put("schema","GFStorage.Q17DraftDisplayInput.v1")
            .put("draft",current).put("baseCatalog",references)
            .put("allowNumericAnalysis",false).put("allowWrite",false)
    }
}
