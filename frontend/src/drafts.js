const PREFIX = "startfind:draft:v1:";

function storage() {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

export function readDraft(key, fallback = null) {
  try {
    const raw = storage()?.getItem(PREFIX + key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

export function writeDraft(key, value) {
  try {
    storage()?.setItem(PREFIX + key, JSON.stringify(value));
  } catch {
    // Storage can be disabled or full; the form must remain usable.
  }
}

export function clearDraft(key) {
  try {
    storage()?.removeItem(PREFIX + key);
  } catch {
    // Clearing a draft is best-effort only.
  }
}
