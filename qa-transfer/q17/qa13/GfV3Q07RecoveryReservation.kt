package org.glukopapa.v3.m00
/** Optional native metadata reservation. Caller holds restore fence and queue lock.
 * Never call into queue, record a fact, or retry. Cancellation is a trusted live
 * PENDING -> CANCELLED transition, not an inference from a missing receipt. */
internal interface GfV3Q07RecoveryReservation {
    fun reserve(id:String,profile:String,revision:Long,epoch:Long)
    fun cancelledBeforeApply(id:String,profile:String,revision:Long,epoch:Long)
}
