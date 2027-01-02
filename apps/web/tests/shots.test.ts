import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import {
  applyOp,
  type EditOp,
  fillGaps,
  hitFrames,
  insertAt,
  isFull,
  moveTo,
  othersFor,
  type Shot,
  stretch,
  swap,
  withFills,
} from "../src/lib/shots";

type Row = [string, string, number, number, number, number];
const shared = JSON.parse(
  readFileSync(
    new URL("../../../services/worker/tests/golden/edit.json", import.meta.url),
    "utf8",
  ),
) as {
  start: number;
  lengths: Record<string, number | null>;
  hits: number[];
  slots: Row[];
  cases: {
    name: string;
    ops: EditOp[];
    changed?: Record<string, Row | null> | null;
    result?: Row[];
    lengths?: Record<string, number>;
    hits?: number[];
    downbeats?: number[];
  }[];
};
const shot = ([id, media_id, start, end, src_in, src_out]: Row): Shot => ({
  ...{ id, media_id, start, end, src_in, src_out },
});
const reel = shared.slots.map(shot);
const lengths = new Map(Object.entries(shared.lengths));
const hits = hitFrames(shared.hits, shared.start);

test.each(shared.cases)(
  "the preview is what the worker makes: $name",
  ({ ops, changed, result, lengths: other, ...more }) => {
    const known = new Map([...lengths, ...Object.entries(other ?? {})]);
    const all = [...shared.hits, ...(more.hits ?? [])];
    const hits = hitFrames(all, shared.start, more.downbeats);
    let shots: Shot[] | null = reel;
    for (const op of ops) shots = shots && applyOp(shots, op, known, hits);
    const plain = shots?.map((one) => ({ ...one, wanted: undefined })) ?? null;
    if (result) return expect(plain).toEqual(result.map(shot));
    const rows = shared.slots.map((row) =>
      changed && row[0] in changed ? changed[row[0]] : row,
    );
    const expected = rows.filter((row) => !!row).map((row) => shot(row));
    expect(plain).toEqual(changed && expected);
  },
);

test("a shot gets longer and shorter from hit to hit", () => {
  const length = (id: string, longer: boolean) => {
    const after = stretch(reel, id, longer, lengths, hits)?.shots;
    const one = after?.find((found) => found.id === id);
    return one && [one.start, one.end, after!.length];
  };
  expect(length("s2", true)).toEqual([1, 3, 4]);
  expect(length("s2", false)).toEqual([1, 2, 5]);
  expect(length("s3", false)).toBeUndefined(); // No hit is left inside it.
  expect(length("s5", false)).toEqual([4.5, 6, 5]); // The last one starts later.
  expect(length("s5", true)).toBeUndefined(); // A photo is 2 seconds at most.
});

const picture = (id: string, seconds: number | null, leftOut = false) => ({
  ...{ id, name: id, seconds, leftOut },
});

test("a file that is left out is replaced by the closest unused one", () => {
  const pictures = [
    picture("far", null),
    picture("p1", null),
    picture("short", 0.5),
    picture("v1", 8, true),
    picture("p2", null),
    picture("p3", null),
    picture("near", 3.5),
    picture("v2", 2.5, true),
  ];
  const { ops, missing } = fillGaps(reel, pictures);
  expect(missing).toBe(0);
  expect(ops).toEqual([
    { op: "replace_slot", slot: "s2", media_id: "far", src_in: 0 },
    { op: "replace_slot", slot: "s4", media_id: "near", src_in: 1.25 },
  ]);
  expect(fillGaps(reel, pictures.slice(1)).missing).toBe(1);
});

test("a long gap gets a file before a short one takes it", () => {
  const pictures = [
    picture("p2", null, true),
    picture("still", null),
    picture("p3", null, true),
    picture("clip", 1),
  ];
  const { ops, missing } = fillGaps(reel, pictures);
  expect(missing).toBe(0);
  expect(ops.map((op) => op.op === "replace_slot" && op.media_id)).toEqual([
    "still",
    "clip",
  ]);
});

test("a change next to a filled gap is kept together with what fills it", () => {
  const pictures = [picture("p3", null, true), picture("v1", 8)];
  const long = new Map([...lengths, ["new", 8]]);
  const { ops: fills } = fillGaps(reel, [...pictures, picture("new", 8)]);
  const shown = applyOp(reel, fills[0]!, long, hits)!;
  // Only because a video follows now: as a photo, it couldn't last longer than 2 seconds.
  const { op } = stretch(shown, "s4", false, long, hits)!;
  expect(applyOp(reel, op, long, hits)).toBeNull();
  const kept = withFills(shown, reel, op, fills, long, hits);
  expect(kept).toEqual([...fills, op]);
  const elsewhere = stretch(shown, "s1", false, long, hits)!.op;
  expect(withFills(shown, reel, elsewhere, fills, long, hits)).toEqual([
    elsewhere,
  ]);
});

test("swapping doesn't repeat what is shown already", () => {
  const pictures = ["p1", "p2", "p3"].map((id) => picture(id, null));
  const ids = (n: number) =>
    othersFor(reel, reel[n]!, pictures).map(({ id }) => id);
  expect(ids(1)).toEqual(["p3"]); // Between p1 and p2.
  // v1 shows 3 to 4.5 of its 8 seconds, so the part after that is the longest.
  expect(swap(reel, reel[0]!, picture("v1", 8))).toMatchObject({
    src_in: 5.75,
  });
  expect(swap(reel, reel[1]!, picture("v1", 8))).toMatchObject({
    src_in: 3.25,
  });
});

test("a shot is dropped at a position", () => {
  const order = (id: string, position: number) =>
    applyOp(reel, moveTo(reel, id, position), lengths, hits)
      ?.map((one) => one.id)
      .join(" ");
  expect(order("s4", 0)).toBe("s4 s1 s2 s3 s5");
  expect(order("s1", 2)).toBe("s2 s3 s1 s4 s5");
  expect(order("s2", 4)).toBe("s1 s3 s4 s5 s2");
  expect(order("s3", 2)).toBeUndefined();
});

test("a file can still be taken back after another shot was moved past it", () => {
  const pictures = [picture("p2", null, true), picture("new", null)];
  const known = new Map([...lengths, ["new", null]]);
  const { ops: fills } = fillGaps(reel, pictures);
  const shown = applyOp(reel, fills[0]!, known, hits)!;
  const op = moveTo(shown, "s4", 0);
  expect(withFills(shown, reel, op, fills, known, hits)).toEqual([op]);
});

test("a file is put where it is dropped, with its middle", () => {
  const late = picture("v1", 8);
  expect(insertAt(reel, "n1", late, 0)).toEqual({
    op: "insert_slot",
    slot: "n1",
    media_id: "v1",
    src_in: 5.75, // The middle of 4.5 to 8, as the rest is in the reel.
    before: "s1",
  });
  expect(insertAt(reel, "n1", late, 5)).toMatchObject({ before: null });
});

test("a file that filled a gap stays if it wouldn't fit after another is put in", () => {
  const hits = hitFrames([...shared.hits, 17.5], shared.start);
  const clip = picture("clip", 0.6);
  const known = new Map([...lengths, ["clip", 0.6]]);
  const { ops: fills } = fillGaps(reel, [picture("p2", null, true), clip]);
  const shown = applyOp(reel, fills[0]!, known, hits)!;
  const op = insertAt(shown, "n1", picture("v1", 8), 0);
  expect(withFills(shown, reel, op, fills, known, hits)).toEqual([
    ...fills,
    op,
  ]);
});

test("a reel is full when it can't end on a later downbeat", () => {
  expect(isFull(reel, hits)).toBe(true); // No hit comes after it.
  expect(isFull(reel, hitFrames([17.5], 10, [17.5]))).toBe(false);
  expect(isFull(reel, hitFrames([14, 17.5], 10, [14]))).toBe(true);
});

test("a trimmed video is shown from its part", () => {
  const shot = { ...reel[0]!, start: 0, end: 1 };
  const clip = {
    id: "trimmed",
    name: "",
    seconds: 10,
    leftOut: false,
    part: { from: 6, to: 9 },
  };
  expect(swap([shot], shot, clip).src_in).toBe(7);
  const shown = {
    ...shot,
    id: "x",
    media_id: "trimmed",
    src_in: 6,
    src_out: 7,
  };
  expect(swap([shot, shown], shot, clip).src_in).toBe(7.5);
  // A part shorter than the shot: around its middle, but never past the end.
  const end = { ...clip, part: { from: 9, to: 10 } };
  expect(swap([shot], { ...shot, end: 2 }, end).src_in).toBe(8);
});

test("a gap isn't filled with what a trim leaves out, nor with what was taken out", () => {
  const trimmed = { ...picture("near", 8), part: { from: 4, to: 4.5 } };
  const files = [
    picture("v1", 8, true),
    trimmed,
    picture("far", 8),
    picture("farther", 8),
  ];
  const filled = (took?: Set<string>, all = files) =>
    fillGaps(reel, all, took).ops.map((op) => "media_id" in op && op.media_id);
  expect(new Set(filled())).toEqual(
    new Set(["far", "farther"].slice(0, filled().length)),
  );
  expect(filled(new Set(["far"]))[0]).toBe("farther");
  expect(filled(undefined, files.slice(0, 2))[0]).toBe("near");
});

test("a file put in after the one that goes starts where it really lands", () => {
  const file = { ...picture("late", 10), part: { from: 4, to: 6 } };
  const [first, second, third] = reel as [Shot, Shot, Shot];
  const op = insertAt(reel, "n1", file, 2, first.id);
  const length = second.end - second.start;
  expect(op).toMatchObject({ before: third.id, out: first.id });
  expect("src_in" in op && op.src_in).toBeCloseTo(5 - length / 2);
});
