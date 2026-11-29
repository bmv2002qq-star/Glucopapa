package org.glukopapa.v3.m00

import java.time.Instant

fun main() {
    val publication = Instant.parse("2026-11-29T12:00:00Z")
    val witness = GfV3Q14FreshResearch.Witness("qa", "qa", 10, 1, "qa-digest", 0)
    fun accepts(offset: Long, elapsedNs: Long) = GfV3Q14FreshResearch.matches(witness,
        witness.id, witness.profile, witness.revision, witness.epoch, witness.digest,
        publication, publication, publication.plusSeconds(offset), elapsedNs)
    check(accepts(10, 10_000_000_000L))
    check(accepts(5, 11_000_000_000L))
    println("v037r2 accepted first wall reading and rollback by 5 seconds within lease")
}
