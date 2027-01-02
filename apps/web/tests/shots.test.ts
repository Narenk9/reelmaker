import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import {
  applyOp,
  type EditOp,
  fillGaps,
  hitFrames,
  type Shot,
  stretch,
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
    changed: Record<string, Row | null> | null;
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
  ({ ops, changed }) => {
    let shots: Shot[] | null = reel;
    for (const op of ops) shots = shots && applyOp(shots, op, lengths, hits);
    const rows = shared.slots.map((row) =>
      changed && row[0] in changed ? changed[row[0]] : row,
    );
    const expected = rows.filter((row) => !!row).map((row) => shot(row));
    expect(shots).toEqual(changed && expected);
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

test("a file that is left out is replaced by the closest unused one", () => {
  const picture = (id: string, seconds: number | null, leftOut = false) => ({
    ...{ id, name: id, seconds, leftOut },
  });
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
