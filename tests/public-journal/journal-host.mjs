// Resolve an optional journal host using only effective Window origins.
export function resolveJournalHost(current, key) {
  try {
    const local = current[key];
    if (local != null) return local;
    const parent = current.parent;
    if (!parent || parent === current) return null;
    const origin = current.origin;
    if (typeof origin !== "string" || !origin || origin === "null") return null;
    if (parent.origin !== origin) return null;
    return parent[key] ?? null;
  } catch {
    return null;
  }
}
