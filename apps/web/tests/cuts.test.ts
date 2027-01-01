import { expect, test } from "vitest";
import { cutsFromTaps, type Hit } from "../src/lib/cuts";

// A beat each half second, with every second one strong, and off-beat hits at times.
const hits: Hit[] = Array.from({ length: 80 }, (_, n) => [
  10 + n * 0.25,
  n % 4 === 0 ? 2 : n % 14 === 5 ? 2 : -0.5,
]);
const song = { hits, start: 10, end: 30 };
const meant = [11, 12, 13, 13.5, 14, 14.75, 16, 17, 18, 18.25 + 0.5, 20, 21];
const late = (by: number) =>
  // People are never equally late.
  meant.map((time, n) => time + by + [0.03, -0.02, 0.01, -0.04][n % 4]!);

test.each([0.1, 0.2, 0.3, 0.4])(
  "taps that come %s seconds late still give the cuts that were meant",
  (by) => {
    expect(cutsFromTaps(late(by), song)).toEqual(meant);
  },
);

test("a few taps are taken as 0.2 seconds late", () => {
  expect(cutsFromTaps([12.22, 15.19], song)).toEqual([12, 15]);
});

test("a tap far from every hit stays where it was", () => {
  expect(
    cutsFromTaps([12.7], {
      ...song,
      hits: [
        [11, 2],
        [14, 2],
      ],
    }),
  ).toEqual([12.5]);
});

test("cuts are never closer than a third of a second", () => {
  const fast = Array.from({ length: 100 }, (_, n) => 11 + n * 0.1);
  const cuts = cutsFromTaps(fast, song);
  expect(cuts.length).toBeGreaterThan(20);
  cuts
    .slice(1)
    .forEach((cut, n) => expect(cut - cuts[n]!).toBeGreaterThan(0.333));
  expect(cutsFromTaps([], song)).toEqual([]);
});

test("cuts too close to the start or the end of the part are left out", () => {
  expect(cutsFromTaps([10.3, 12.2, 29.95, 30.5], song)).toEqual([12]);
});
