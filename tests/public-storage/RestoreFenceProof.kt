package org.glukopapa.v3.m00

fun main() {
    val fence = GfV3RestoreFence
    val (old, value) = fence.capture { "synthetic-record" }
    check(value == "synthetic-record" && fence.isPresentationCurrent(old))
    val invalidations = mutableListOf<Long>()
    val registration = fence.observePresentationInvalidation { invalidations.add(it) }
    val observerFailure = fence.observePresentationInvalidation { error("synthetic observer exception") }
    try {
        check(fence.restore(old) { "synthetic-restored" } == "synthetic-restored")
        val current = fence.capture { Unit }.first
        check(current == old + 1 && invalidations == listOf(current))
        check(!fence.isPresentationCurrent(old))
        var entered = false
        check(fence.ifCurrent(old, { "stale" }, { entered = true; "entered" }) == "stale" && !entered)
        check(runCatching { fence.requireCurrent(old) { entered = true } }.exceptionOrNull()?.message == "RESTORE_EPOCH_CHANGED")
        check(!entered)
        check(runCatching { fence.restore(old) { entered = true } }.isFailure && !entered)
        check(fence.requireCurrent(current) { "current" } == "current")
        registration.close()
        check(runCatching { fence.restore(current) { error("synthetic restore failure") } }.isFailure)
        check(!fence.isPresentationCurrent(current))
        check(invalidations == listOf(current))
    } finally {
        registration.close()
        observerFailure.close()
    }
    println("V3 RESTORE FENCE SYNTHETIC JVM PASS")
}
