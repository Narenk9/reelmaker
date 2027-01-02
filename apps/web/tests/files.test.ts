import { expect, test } from "vitest";
import {
  aimAt,
  aimed,
  movedBefore,
  moveFile,
  movePart,
  ofKind,
  partOrAll,
  type Picture,
} from "@/lib/files";

const file = (id: string): Picture => ({
  id,
  name: id,
  seconds: id.startsWith("v") ? 5 : null,
  leftOut: false,
});
const all = ["p1", "v1", "p2", "p3", "v2", "p4"].map(file);
const move = (id: string, over: string, shown = all) =>
  moveFile(all, id, movedBefore(all, shown, id, over))
    .map((one) => one.id)
    .join(" ");

test("a file takes the place it is dragged to", () => {
  expect(move("p3", "v1")).toBe("p1 p3 v1 p2 v2 p4");
  expect(move("v1", "v2")).toBe("p1 p2 p3 v2 v1 p4");
  expect(move("v2", "p1")).toBe("v2 p1 v1 p2 p3 p4");
  expect(move("p1", "p4")).toBe("v1 p2 p3 v2 p4 p1");
});

test("with only some files in sight, it goes next to what the user sees", () => {
  const photos = ofKind(all, "Photos");
  expect(move("p1", "p3", photos)).toBe("v1 p2 p3 p1 v2 p4");
  expect(move("p4", "p3", photos)).toBe("p1 v1 p2 p4 p3 v2");
});

test("the part of a video stays in the video, and at least a second long", () => {
  const part = { from: 2, to: 5 };
  expect(movePart(part, "from", 3, 8)).toEqual({ from: 3, to: 5 });
  expect(movePart(part, "from", 4.8, 8)).toEqual({ from: 4, to: 5 });
  expect(movePart(part, "from", -1, 8)).toEqual({ from: 0, to: 5 });
  expect(movePart(part, "to", 1, 8)).toEqual({ from: 2, to: 3 });
  expect(movePart(part, "to", 9, 8)).toEqual({ from: 2, to: 8 });
  expect(movePart(part, "both", 7, 8)).toEqual({ from: 5, to: 8 });
  expect(movePart(part, "both", 0.5, 8)).toEqual({ from: 0.5, to: 3.5 });
});

test("all of a video is no part", () => {
  expect(partOrAll({ from: 0, to: 8 }, 8.01)).toBeNull();
  expect(partOrAll({ from: 0, to: 7 }, 8)).toEqual({ from: 0, to: 7 });
});

test("previews show the part of a picture that the reel shows", () => {
  const wide = aimAt([[0, 0.158], [3, 0.5], [3.5, 0.842]], 1920, 1080); // prettier-ignore
  expect(aimed(wide, 0, 2)).toBe("0% 50%");
  expect(aimed(wide, 3, 3.1)).toBe("50% 50%");
  expect(aimed(wide, 3, 4)).toBe("75% 50%");
  expect(aimed(wide, 8, 9)).toBeUndefined();
  expect(aimed(aimAt([[0, 0.5]], 1000, 3000))).toBe("50% 50%");
  expect(aimAt([[0, 0.2]], 1080, 1920)).toBeUndefined();
  expect(aimAt(null, 1920, 1080)).toBeUndefined();
});
