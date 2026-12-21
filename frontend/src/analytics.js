const COUNTER_ID = 115163962;

const GOALS = new Set([
  "session_started",
  "profile_saved",
  "project_created",
  "project_published",
  "application_sent",
  "application_accepted",
  "team_member_joined",
  "project_task_created",
]);

const SCREENS = new Set([
  "role_select",
  "add_role",
  "home",
  "projects",
  "specialists",
  "matches",
  "inbox",
  "favorites",
  "profile",
  "catalog",
  "applications",
  "teams",
]);

const ROLES = new Set(["founder", "specialist", "none"]);

function getTracker() {
  const browser = globalThis.window;
  if (!browser || typeof browser.ym !== "function") return null;
  return { browser, ym: browser.ym };
}

/**
 * Send a named product goal to the already-installed Yandex.Metrika counter.
 * Only allow-listed event names are sent; user-entered values and identifiers
 * are intentionally never included.
 */
export function trackGoal(goal) {
  if (!GOALS.has(goal)) return false;
  const tracker = getTracker();
  if (!tracker) return false;

  try {
    tracker.ym(COUNTER_ID, "reachGoal", goal);
    return true;
  } catch {
    return false;
  }
}

/**
 * Register a virtual page view for the tab-based Telegram Mini App.
 * The virtual URL contains only a fixed screen name and role, never user data.
 */
export function trackScreen(screen, role) {
  const tracker = getTracker();
  if (!tracker) return false;

  const safeScreen = SCREENS.has(screen) ? screen : "unknown";
  const safeRole = ROLES.has(role) ? role : "none";
  const { origin, pathname } = tracker.browser.location || {};
  if (!origin || !pathname) return false;

  const virtualUrl = `${origin}${pathname}#/${safeRole}/${safeScreen}`;
  const title = `Startfind · ${safeRole} · ${safeScreen}`;

  try {
    tracker.ym(COUNTER_ID, "hit", virtualUrl, { title });
    return true;
  } catch {
    return false;
  }
}
