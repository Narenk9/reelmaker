import { NextRequest } from "next/server";
import { beforeEach, expect, test, vi } from "vitest";
import { authMessage, authProblem } from "../src/lib/auth-messages";
import { config, proxy } from "../src/proxy";

beforeEach(() => {
  vi.stubEnv("SUPABASE_URL", "http://supabase.test");
  vi.stubEnv("SUPABASE_PUBLISHABLE_KEY", "test-key");
  vi.stubGlobal("fetch", () =>
    Promise.reject(new Error("no network in tests")),
  );
});

const visit = (path: string, cookie = "") =>
  proxy(new NextRequest(`http://app.test${path}`, { headers: { cookie } }));

test.each(["/", "/projects/1", "/auth/other", "/sign-in/x"])(
  "a signed-out visitor to %s is sent to sign in",
  async (path) => {
    expect((await visit(path)).headers.get("location")).toBe(
      "http://app.test/sign-in",
    );
  },
);

test("a made-up session cookie doesn't count as signed in", async () => {
  const token = ["e30", "eyJzdWIiOiJ4IiwiZXhwIjo5OTk5OTk5OTk5fQ", "x"].join(
    ".",
  );
  const session = {
    access_token: token,
    refresh_token: "x",
    expires_at: 9999999999,
    user: {},
  };
  const cookie = `sb-supabase-auth-token=${encodeURIComponent(JSON.stringify(session))}`;
  expect((await visit("/", cookie)).headers.get("location")).toBe(
    "http://app.test/sign-in",
  );
});

test.each(["/sign-in", "/privacy", "/auth/confirm", "/auth/callback"])(
  "%s is public",
  async (path) => {
    expect((await visit(path)).headers.get("location")).toBeNull();
  },
);

test("the health check doesn't need Supabase", () => {
  const matcher = new RegExp(`^${config.matcher[0]}$`);
  expect("/health").not.toMatch(matcher);
  expect("/healthy").toMatch(matcher);
});

test("an uninvited person is told to ask for an invite", () => {
  expect(authMessage(authProblem("not_invited", 403))).toBe(
    "Ask the owner for an invite.",
  );
  expect(authMessage(authProblem("rate limit", 429))).toMatch(/wait a minute/);
  expect(authMessage(authProblem(null))).toMatch(/Something went wrong/);
});

test("the page shows only its own messages", () => {
  expect(authMessage("<b>call this number</b>")).toBeUndefined();
  expect(authMessage("constructor")).toBeUndefined();
});
