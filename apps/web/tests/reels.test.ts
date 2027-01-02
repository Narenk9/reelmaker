import { readFileSync } from "node:fs";
import { beforeEach, expect, test, vi } from "vitest";
import {
  canRemove,
  fileState,
  ofKind,
  waitingFor,
  mergeRows,
} from "../src/lib/files";
import {
  type Choices,
  fileName,
  isShort,
  leftOut,
  listed,
  notInReel,
  reelProblem,
} from "../src/lib/reels";
import { signRead } from "../src/lib/storage/sign";
import { NOT_UPLOADED, UPLOADED, WAITING } from "../src/lib/uploads";

const root = new URL("../../../", import.meta.url);
const read = (path: string) => readFileSync(new URL(path, root), "utf8");

beforeEach(() => {
  for (const name of [
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
  ])
    vi.stubEnv(name, "test");
});

test("every reason for not making a reel is explained", () => {
  const sql = read("supabase/migrations/20270101800000_make_reel.sql");
  const codes = [...sql.matchAll(/raise exception '(\w+)'/g)]
    .map((match) => match[1]!)
    .filter((code) => code !== "not_found");
  expect(codes).toHaveLength(3);
  for (const code of [...codes, "too_little_media"])
    expect(reelProblem(code), code).not.toBe(reelProblem(null));
});

test("every reason for leaving a file out is explained", () => {
  const code = read("services/worker/reelmaker_worker/media/prepare.py");
  const reasons = [...code.matchAll(/(?:BadFile\(|bad=)"(\w+)"/g)].map(
    (match) => match[1]!,
  );
  expect(new Set(reasons).size).toBe(3);
  for (const reason of [...reasons, "too_slow", "duplicate"])
    expect(fileState("skipped", reason), reason).not.toBe(
      fileState("failed", "gave_up"),
    );
});

test("only files that are not used can be removed", () => {
  const removable = (status: string) =>
    canRemove({ id: "1", name: "a", state: fileState(status, "broken") });
  expect(["pending", "skipped", "failed"].every(removable)).toBe(true);
  expect(["uploaded", "ingested"].some(removable)).toBe(false);
});

test("news from the server doesn't disturb running uploads", () => {
  const row = (id: string, state: string) => ({ id, name: id, state });
  const shown = [
    row("a", "40%"),
    row("b", UPLOADED),
    row("c", WAITING),
    row("gone", UPLOADED),
    row("just arrived", UPLOADED),
  ];
  const saved = [
    row("a", NOT_UPLOADED),
    row("b", fileState("ingested", null)),
    row("old", NOT_UPLOADED),
    row("just arrived", NOT_UPLOADED),
  ];
  const merged = mergeRows(shown, saved);
  expect(merged.map(({ id, state }) => [id, state])).toEqual([
    ["a", "40%"],
    ["b", "Ready"],
    ["old", NOT_UPLOADED],
    ["just arrived", UPLOADED],
    ["c", WAITING],
  ]);
  expect(waitingFor(merged)).toMatch(/uploading/);
  expect(waitingFor([])).toBeNull();
});

test("the user hears which files are left out", () => {
  expect(leftOut(["ingested", "ingested"])).toBeNull();
  expect(leftOut(["pending", "skipped", "failed", "ingested"])).toBe(
    "Your reel will leave out 1 file not uploaded yet and 2 files that can't be used.",
  );
});

test("a saved video gets a safe name", async () => {
  expect(fileName('Goa/2026: "fun"\n', "no_audio")).toBe(
    "Goa 2026 fun (no song).mp4",
  );
  expect(fileName("गोवा ट्रिप", "with_audio")).toBe("गोवा ट्रिप (with song).mp4");
  const url = new URL(await signRead("k", fileName("It's ट्र", "no_audio")));
  const header = url.searchParams.get("response-content-disposition")!;
  expect(header).toMatch(/^attachment; filename\*=UTF-8''[\w%.-]+$/);
  expect(decodeURIComponent(header.split("''")[1]!)).toBe(
    "It's ट्र (no song).mp4",
  );
  expect(new URL(await signRead("k")).search).not.toContain("disposition");
});

test("only too few files are blamed for a short reel", () => {
  const reel = { version: "v", start: 0, song: null };
  expect(isShort({ ...reel, duration: 32, part: 60 })).toBe(true);
  expect(isShort({ ...reel, duration: 58, part: 60 })).toBe(false);
  expect(isShort({ ...reel, duration: 52, part: 53 })).toBe(false);
});

test("pictures can be shown by kind", () => {
  const files = [
    { id: "1", name: "a.jpg", seconds: null, leftOut: false },
    { id: "2", name: "b.mp4", seconds: 4, leftOut: true },
  ];
  const ids = (kind: Parameters<typeof ofKind>[1]) =>
    ofKind(files, kind).map(({ id }) => id);
  expect(ids("All")).toEqual(["1", "2"]);
  expect(ids("Photos")).toEqual(["1"]);
  expect(ids("Videos")).toEqual(["2"]);
  expect(ids("Left out")).toEqual(["2"]);
});

test("it says which choices aren't in the reel yet", () => {
  const made: Choices = {
    song: { audio_key: "s", start_s: 10, cuts: null },
    files: ["a", "b", "c"],
    parts: { b: [1, 3] },
  };
  const all = new Set(["a", "b", "c"]);
  const since = (now: Partial<Choices>, inReel = all) => {
    const { files, others } = notInReel(made, { ...made, ...now }, inReel);
    return [files, ...others].filter((one) => one !== null);
  };
  expect(since({})).toEqual([]);
  expect(since({ files: ["b", "a", "c"] })).toEqual(["the new order"]);
  expect(since({ files: ["a", "b"] })).toEqual(["1 file left out"]);
  // Taken out of the reel by hand, and left out of the next one too.
  expect(since({ files: ["a", "b"] }, new Set(["a", "b"]))).toEqual([]);
  expect(since({ files: ["a", "d", "b", "c", "e"] })).toEqual(["2 more files"]);
  // One of them was already put in by hand.
  expect(since({ files: ["a", "b", "c", "d"] }, new Set([...all, "d"]))).toEqual([]); // prettier-ignore
  expect(since({ parts: { a: [0, 2] } })).toEqual(["the new part of 2 videos"]);
  expect(since({ song: { ...made.song!, start_s: 20 } })).toEqual(["the new part of the song"]); // prettier-ignore
  expect(since({ song: { ...made.song!, cuts: [11] } })).toEqual(["your cuts"]);
  expect(since({ song: { ...made.song!, audio_key: "t" } })).toEqual(["the new song"]); // prettier-ignore
  expect(since({ song: null })).toEqual([]);
  expect(notInReel(null, made, all)).toEqual({ files: null, others: [] });
});

test("words are listed as in a sentence", () => {
  expect(listed(["a"])).toBe("a");
  expect(listed(["a", "b", "c"])).toBe("a, b and c");
});
