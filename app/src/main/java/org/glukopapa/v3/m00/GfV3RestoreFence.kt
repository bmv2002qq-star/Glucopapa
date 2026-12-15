package org.glukopapa.v3.m00

/** Process-local epoch for the single application database. The epoch is NOT a medical
 * revision and is never persisted/restored. Do not hold the fence during source I/O.
 * Restore and guarded commits are mutually exclusive; stale requests fail closed.
 * Failed restore attempts conservatively invalidate older requests as well. */
internal object GfV3RestoreFence {
    private val gate=Any()
    @Volatile private var epoch=0L

    // Observers only enqueue UI invalidation. They do not access the database
    // or wait for rendering. Reads and guarded commits still use the original lock.
    private val presentationObservers=java.util.concurrent.CopyOnWriteArrayList<(Long)->Unit>()
    fun isPresentationCurrent(expected:Long):Boolean=expected==epoch
    fun observePresentationInvalidation(onInvalidated:(Long)->Unit):AutoCloseable {
        presentationObservers.add(onInvalidated)
        return AutoCloseable{presentationObservers.remove(onInvalidated)}
    }

    fun <T> capture(read:()->T):Pair<Long,T> = synchronized(gate){epoch to read()}
    fun <T> requireCurrent(expected:Long, action:()->T):T = synchronized(gate){
        check(expected==epoch){"RESTORE_EPOCH_CHANGED"};action()
    }
    fun <T> ifCurrent(expected:Long, stale:()->T, action:()->T):T = synchronized(gate){
        if(expected!=epoch)stale() else action()
    }
    fun <T> restore(expected:Long?=null,action:()->T):T = synchronized(gate){
        check(expected==null||expected==epoch){"RESTORE_EPOCH_CHANGED"}
        epoch=Math.addExact(epoch,1L)
        val invalidated=epoch
        presentationObservers.forEach{ observer -> try{observer(invalidated)}catch(_:Exception){/* presentation observers cannot veto restore */} }
        action()
    }
}
