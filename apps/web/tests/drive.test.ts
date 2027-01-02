import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { driveProblem, parseFolder, refusal } from "../src/lib/drive";
import { canRemove, fileState } from "../src/lib/files";

const root = new URL("../../../", import.meta.url);
const read = (path: string) => readFileSync(new URL(path, root), "utf8");
const id = "1AbC-dEf_GhIjKlMnOpQrStUvWxYz";

test.each([
  [`https://drive.google.com/drive/folders/${id}?usp=sharing`, null],
  [` https://drive.google.com/drive/u/1/folders/${id}\n`, null],
  [`https://drive.google.com/open?id=${id}`, null],
  [`https://drive.google.com/drive/folders/${id}?resourcekey=0-aB`, "0-aB"],
])("%s is a folder", (link, resourceKey) => {
  expect(parseFolder(link)).toEqual({ folder: id, resourceKey });
});

test.each([
  "",
  "my folder",
  `https://drive.google.com/file/d/${id}/view`,
  `https://drive.google.com.evil.test/drive/folders/${id}`,
  `https://evil.test/drive/folders/${id}`,
  "https://drive.google.com/drive/folders/a'b",
  "https://photos.app.goo.gl/AbCdEfGhIjKl",
])("%j is not a folder", (link) => {
  expect(parseFolder(link)).toBeNull();
});

test("every problem is explained", () => {
  const sql = read("supabase/migrations/20270102100000_drive_import.sql");
  const worker = read(
    "services/worker/reelmaker_worker/jobs/handlers/drive.py",
  );
  const raised = [...sql.matchAll(/raise exception '(\w+)'/g)]
    .map((match) => match[1]!)
    .filter((code) => code !== "not_found");
  const failed = [...worker.matchAll(/"state": "failed", "problem": "(\w+)"/g)];
  const codes = [...raised, ...failed.map((match) => match[1]!)];
  expect(new Set(codes).size).toBe(4);
  for (const code of codes)
    expect(driveProblem(code), code).not.toBe(driveProblem("gave_up"));
  expect(refusal("not_downloadable")).not.toBe(refusal("unknown"));
});

test("a file on its way from Drive isn't called missing", () => {
  const state = fileState("pending", null, "drive");
  expect(state).not.toBe(fileState("pending", null, "device"));
  expect(canRemove({ id: "1", name: "a", state })).toBe(false);
});
