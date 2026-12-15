-- Audited subset of V3 schema v2: no domain data or writers.
CREATE TABLE IF NOT EXISTS v3_meta (
  id INTEGER PRIMARY KEY CHECK(id=1),
  api_schema INTEGER NOT NULL DEFAULT 3 CHECK(api_schema=3),
  revision INTEGER NOT NULL DEFAULT 0 CHECK(revision>=0),
  profile_id TEXT UNIQUE,
  timezone TEXT,
  CHECK((profile_id IS NULL AND timezone IS NULL) OR (profile_id IS NOT NULL AND timezone IS NOT NULL))
);
INSERT OR IGNORE INTO v3_meta(id,api_schema,revision,profile_id,timezone) VALUES(1,3,0,NULL,NULL);
CREATE TABLE IF NOT EXISTS v3_events (
  event_id TEXT PRIMARY KEY,
  profile_id TEXT NOT NULL,
  event_type TEXT NOT NULL CHECK(event_type IN ('insulin_injection','meal','correction','other')),
  event_status TEXT NOT NULL CHECK(event_status IN ('confirmed','recorded','corrected')),
  occurred_at_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  source_module TEXT NOT NULL,
  idempotency_key TEXT UNIQUE NOT NULL,
  created_revision INTEGER NOT NULL CHECK(created_revision>0)
);
CREATE INDEX IF NOT EXISTS idx_v3_event_profile_time ON v3_events(profile_id,occurred_at_utc);
