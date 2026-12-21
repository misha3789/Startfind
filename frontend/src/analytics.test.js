import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import { trackGoal, trackScreen } from "./analytics.js";

const originalWindow = globalThis.window;

afterEach(() => {
  if (originalWindow === undefined) {
    delete globalThis.window;
  } else {
    globalThis.window = originalWindow;
  }
});

test("tracking safely does nothing when Yandex.Metrika is unavailable", () => {
  delete globalThis.window;
  assert.equal(trackGoal("project_published"), false);
  assert.equal(trackScreen("home", "founder"), false);
});

test("only allow-listed goals are sent to the configured counter", () => {
  const calls = [];
  globalThis.window = {
    ym: (...args) => calls.push(args),
    location: { origin: "https://startfind.example", pathname: "/" },
  };

  assert.equal(trackGoal("application_sent"), true);
  assert.equal(trackGoal("unknown_goal"), false);
  assert.deepEqual(calls, [[115163962, "reachGoal", "application_sent"]]);
});

test("virtual screen views use only role and fixed screen identifiers", () => {
  const calls = [];
  globalThis.window = {
    ym: (...args) => calls.push(args),
    location: { origin: "https://startfind.example", pathname: "/app" },
  };

  assert.equal(trackScreen("home", "founder"), true);
  assert.equal(calls.length, 1);
  assert.equal(calls[0][0], 115163962);
  assert.equal(calls[0][1], "hit");
  assert.equal(calls[0][2], "https://startfind.example/app#/founder/home");
  assert.deepEqual(calls[0][3], { title: "Startfind · founder · home" });
  assert.doesNotMatch(JSON.stringify(calls), /telegram_id|project_title|email|motivation/i);
});
