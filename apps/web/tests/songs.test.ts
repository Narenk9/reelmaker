import { expect, test, vi } from "vitest";
import { type Song, songProblem, songState } from "../src/lib/songs";
import { signWhole } from "../src/lib/storage/sign";

const song = (change: Partial<Song>): Song => ({
  title: "Song",
  status: "analyzed",
  error: null,
  start: 87.2,
  end: 147.2,
  ...change,
});

test("a finished song shows the part that will be used", () => {
  expect(songState(song({}))).toBe("Ready. Your reel will use 1:27 to 2:27.");
  expect(songState(song({ start: 0, end: 60 }))).toContain("0:00 to 1:00");
});

test("every refusal is explained", () => {
  for (const code of [
    "rights_required",
    "bad_title",
    "empty",
    "too_big",
    "not_audio",
    "too_short",
    "too_long",
    "no_beat",
  ]) {
    expect(songProblem(code)).not.toBe(songProblem("gave_up"));
    expect(songState(song({ status: "skipped", error: code }))).toBe(
      songProblem(code),
    );
  }
});

test("a song's link stores only that file, at that size, for 15 minutes", async () => {
  for (const name of [
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
  ])
    vi.stubEnv(name, "test");
  const key = "projects/p1/audio/s1";
  const url = new URL(await signWhole({ key, bytes: 20_000_000 }));
  expect(url.pathname).toMatch(/projects\/p1\/audio\/s1$/);
  expect(url.searchParams.get("X-Amz-SignedHeaders")).toContain(
    "content-length",
  );
  expect(Number(url.searchParams.get("X-Amz-Expires"))).toBe(900);
});
