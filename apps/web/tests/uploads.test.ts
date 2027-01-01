import { beforeEach, expect, test, vi } from "vitest";
import { NextRequest } from "next/server";
import { proxy } from "../src/proxy";
import { PART_BYTES } from "../src/lib/storage/parts";
import { signUpload, type UploadRequest } from "../src/lib/storage/sign";
import { fileType, uploadProblem } from "../src/lib/uploads";

beforeEach(() => {
  for (const name of [
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
  ]) {
    vi.stubEnv(name, "test");
  }
  vi.stubEnv("R2_BUCKET", "bucket");
});

const key = "projects/p1/originals/m1";
const small = { key, bytes: 1000 };
const big = { key, bytes: 2 * PART_BYTES + 5 };
const link = async (file: typeof small, request: UploadRequest) =>
  new URL((await signUpload(file, request))!);

test("links open only this file, for 15 minutes at most", async () => {
  const requests = [
    { method: "POST" },
    { method: "POST", uploadId: "u" },
    { method: "GET", uploadId: "u" },
    { method: "DELETE", uploadId: "u" },
    { method: "PUT", uploadId: "u", partNumber: 1 },
  ];
  for (const request of requests) {
    const sneaky = { ...request, key: "projects/p2/originals/m2" };
    const url = await link(big, sneaky);
    expect(url.pathname).toMatch(/projects\/p1\/originals\/m1$/);
    expect(Number(url.searchParams.get("X-Amz-Expires"))).toBeLessThanOrEqual(
      900,
    );
  }
});

test("the size is part of the signature", async () => {
  const signed = async (...args: Parameters<typeof link>) =>
    (await link(...args)).searchParams.get("X-Amz-SignedHeaders");
  expect(await signed(small, { method: "PUT" })).toContain("content-length");
  expect(
    await signed(big, { method: "PUT", uploadId: "u", partNumber: 3 }),
  ).toContain("content-length");
});

test.each<[string, UploadRequest]>([
  ["deleting a stored file", { method: "DELETE" }],
  ["reading a stored file", { method: "GET" }],
  ["a big file in one piece", { method: "PUT" }],
  ["a part past the end", { method: "PUT", uploadId: "u", partNumber: 4 }],
  ["part 0", { method: "PUT", uploadId: "u", partNumber: 0 }],
  ["half a part", { method: "PUT", uploadId: "u", partNumber: 1.5 }],
  ["an empty upload id", { method: "DELETE", uploadId: "" }],
  ["an odd upload id", { method: "DELETE", uploadId: { a: 1 } }],
  ["an unknown method", { method: "PATCH", uploadId: "u" }],
])("no link for %s", async (_, request) => {
  expect(await signUpload(big, request)).toBeNull();
});

test("a signed-out upload request gets a plain refusal", async () => {
  vi.stubEnv("SUPABASE_URL", "http://supabase.test");
  vi.stubEnv("SUPABASE_PUBLISHABLE_KEY", "test-key");
  const response = await proxy(
    new NextRequest("http://app.test/api/uploads/sign"),
  );
  expect(response.status).toBe(401);
});

test("every refusal is explained", () => {
  for (const code of [
    "type",
    "empty",
    "too_many",
    "too_big",
    "already_added",
  ]) {
    expect(uploadProblem(code)).not.toBe(uploadProblem("unknown"));
  }
});

test.each([
  ["a.jpg", "image/jpeg", "image/jpeg"],
  ["a.HEIC", "", "image/heic"],
  ["clip.MOV", "application/octet-stream", "video/quicktime"],
  ["photo", "image/png", "image/png"],
  ["notes.pdf", "application/pdf", "application/pdf"],
  ["notes", "", ""],
])("%s labelled %j counts as %j", (name, type, expected) => {
  expect(fileType({ name, type })).toBe(expected);
});
