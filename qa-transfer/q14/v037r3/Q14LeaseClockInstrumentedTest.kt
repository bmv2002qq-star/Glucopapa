package org.glukopapa.v3.m00

import java.time.Instant
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test

class Q14LeaseClockInstrumentedTest {
    @Test fun q14ObservedWallClockRollbackInvalidatesCurrentWitness() {
        val key = GfV3Q14FreshResearch.DatabaseKey("qa/q14.db", 1, 2)
        val other = key.copy(inode = 3)
        val lease = GfV3Q14FreshResearch.LeaseSlot()
        val witness = GfV3Q14FreshResearch.Witness("qa", "qa", 10, 1, "qa-digest", 0)
        val captured = Instant.parse("2026-11-29T12:00:00Z")
        val firstRead = captured.plusSeconds(10)
        val rolledBackRead = captured.plusSeconds(5)

        lease.publish(key, witness)
        assertFalse(lease.observeWallRead(other, witness, firstRead))
        assertTrue(lease.observeWallRead(key, witness, firstRead))
        assertTrue(lease.observeWallRead(key, witness, firstRead))
        // The older wall reading still passes the age bounds on its own.
        assertTrue(GfV3Q14FreshResearch.matches(witness, witness.id, witness.profile,
            witness.revision, witness.epoch, witness.digest, captured, captured, rolledBackRead, 11_000_000_000L))
        assertFalse(lease.observeWallRead(key, witness, rolledBackRead))
        assertNull(lease.get(key))

        val replacement = witness.copy(revision = 11)
        lease.publish(key, replacement)
        assertTrue(lease.observeWallRead(key, replacement, rolledBackRead))
        assertFalse(lease.observeWallRead(key, witness, captured))
        lease.invalidate(key, witness)
        assertSame(replacement, lease.get(key))
    }
}
