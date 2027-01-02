import { afterEach, expect, test, vi } from "vitest";
import { canRemove, fileState } from "../src/lib/files";
import {
  claims,
  counted,
  hasFailed,
  isReady,
  millis,
  openPicked,
  photosProblem,
  type PickedItem,
  TooBig,
} from "../src/lib/photos";

afterEach(() => vi.unstubAllGlobals());

const BASE = "https://lh3.googleusercontent.com/ppa/abc";
function googleAnswers(...answers: Response[]) {
  const asked = vi.fn<typeof fetch>(async () => answers.shift()!);
  vi.stubGlobal("fetch", asked);
  return asked;
}
const moved = (to: string) =>
  new Response(null, { status: 302, headers: { location: to } });

test("a photo is asked for as a whole, with the token", async () => {
  const asked = googleAnswers(new Response("bytes"));
  const found = await openPicked(BASE, false, "t0ken");
  expect("body" in found && (await new Response(found.body).text())).toBe(
    "bytes",
  );
  const [url, init] = asked.mock.calls[0]!;
  expect(String(url)).toBe(`${BASE}=d`);
  expect(init?.headers).toEqual({ Authorization: "Bearer t0ken" });
});

test.each([
  "http://lh3.googleusercontent.com/a",
  "https://googleusercontent.com.evil.test/a",
  "https://evilgoogleusercontent.com/a",
  "https://4.3.2.1.bc.googleusercontent.com/a",
  "https://lh3.googleusercontent.com:8443/a",
  "https://lh3.googleusercontent.com@evil.test/a",
  "http://169.254.169.254/latest",
  "file:///etc/passwd",
  "nonsense",
])("%s is never asked", async (address) => {
  const asked = googleAnswers();
  expect(await openPicked(address, false, "t")).toEqual({
    problem: "bad_address",
  });
  expect(asked).not.toHaveBeenCalled();
});

test("a redirect is followed only to Google", async () => {
  googleAnswers(
    moved("https://video-downloads.googleusercontent.com/x"),
    new Response("v"),
  );
  expect(await openPicked(BASE, true, "t")).toHaveProperty("body");
  const asked = googleAnswers(moved("https://evil.test/"));
  expect(await openPicked(BASE, true, "t")).toEqual({ problem: "bad_address" });
  expect(asked).toHaveBeenCalledTimes(1);
});

test.each([
  [401, "expired"],
  [403, "refused"],
  [429, "busy"],
  [500, "busy"],
])("answer %i means %s", async (status, problem) => {
  googleAnswers(new Response(null, { status }));
  expect(await openPicked(BASE, false, "t")).toEqual({ problem });
});

test("a file is counted, and stopped when it is too big", async () => {
  const pass = (max: number) => {
    const counter = counted(max);
    const body = new Response("12345").body!.pipeThrough(counter.stream);
    return { text: new Response(body).text(), counter };
  };
  const fits = pass(5);
  expect(await fits.text).toBe("12345");
  expect(fits.counter.bytes()).toBe(5);
  await expect(pass(4).text).rejects.toBeInstanceOf(TooBig);
});

const item = (type: string, processingStatus?: string): PickedItem => ({
  id: "1",
  type,
  mediaFile: {
    baseUrl: BASE,
    mimeType: type === "VIDEO" ? "video/quicktime" : "image/heic",
    filename: "a.mov",
    mediaFileMetadata: { videoMetadata: { processingStatus } },
  },
});

test("videos are converted to MP4, and have to be ready", () => {
  expect(claims(item("VIDEO")).type).toBe("video/mp4");
  expect(claims(item("PHOTO")).type).toBe("image/heic");
  expect(isReady(item("VIDEO", "PROCESSING"))).toBe(false);
  expect(isReady(item("VIDEO", "READY"))).toBe(true);
  expect(isReady(item("PHOTO"))).toBe(true);
  expect(hasFailed(item("VIDEO", "FAILED"))).toBe(true);
});

test("a photo that isn't copied yet can be removed", () => {
  const state = fileState("pending", null, "photos");
  expect(canRemove({ id: "1", name: "a", state })).toBe(true);
});

test("every problem is explained", () => {
  for (const code of ["closed", "blocked", "denied", "expired", "timeout"])
    expect(photosProblem(code)).not.toBe(photosProblem("failed"));
  expect(millis("3.5s", 1)).toBe(3500);
  expect(millis(undefined, 1)).toBe(1);
});
