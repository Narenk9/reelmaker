/** What the page needs to know about one item chosen in Google Photos. */
export type PickedItem = {
  id: string;
  type: string;
  /** When it was taken. */
  createTime?: string;
  mediaFile: {
    baseUrl: string;
    mimeType: string;
    filename: string;
    mediaFileMetadata?: { videoMetadata?: { processingStatus?: string } };
  };
};

export const isVideo = (item: PickedItem) => item.type === "VIDEO";

/** Google converts new videos first, and gives them out only after that. */
export const isReady = (item: PickedItem) =>
  !isVideo(item) || status(item) === "READY";
export const hasFailed = (item: PickedItem) => status(item) === "FAILED";
const status = (item: PickedItem) =>
  item.mediaFile.mediaFileMetadata?.videoMetadata?.processingStatus;

/** The name and type of the copy. Videos arrive converted, as MP4. */
export const claims = (item: PickedItem) => ({
  name: item.mediaFile.filename || (isVideo(item) ? "video.mp4" : "photo.jpg"),
  type: isVideo(item) ? "video/mp4" : item.mediaFile.mimeType,
  ref: item.id,
  time: item.createTime ?? null, // The converted copy of a video may have lost it.
});

const MAX_REDIRECTS = 3;

// Not every name under googleusercontent.com: customers of Google Cloud have some too.
const HOSTS = /^(lh\d+|video-downloads)\.googleusercontent\.com$/;
const isGooglesFile = (url: URL) =>
  url.protocol === "https:" && HOSTS.test(url.hostname) && !url.port;

export type CopyProblem = "bad_address" | "expired" | "refused" | "busy";

/**
 * Opens one chosen file. The address comes from the browser, so only Google's own file servers
 * are asked, also after a redirect. Nobody can use this to reach another server, or to send
 * the token there.
 */
export async function openPicked(
  baseUrl: string,
  video: boolean,
  token: string,
  signal?: AbortSignal,
): Promise<{ body: ReadableStream<Uint8Array> } | { problem: CopyProblem }> {
  let url = URL.parse(`${baseUrl}=${video ? "dv" : "d"}`);
  for (let hops = 0; hops <= MAX_REDIRECTS; hops++) {
    if (!url || !isGooglesFile(url)) {
      console.warn("Not a file server of Google Photos:", url?.hostname);
      return { problem: "bad_address" };
    }
    const response = await fetch(url, {
      headers: { Authorization: `Bearer ${token}` },
      redirect: "manual",
      cache: "no-store",
      signal,
    }).catch(() => null);
    if (!response) return { problem: "busy" };
    const next = response.headers.get("location");
    if (response.status >= 300 && response.status < 400 && next) {
      await response.body?.cancel();
      url = URL.parse(next, url);
      continue;
    }
    if (response.ok && response.body) return { body: response.body };
    await response.body?.cancel();
    if (response.status === 401) return { problem: "expired" };
    if (response.status === 429 || response.status >= 500)
      return { problem: "busy" };
    return { problem: "refused" };
  }
  return { problem: "refused" };
}

/** Passes a file on and counts it. It stops with an error after `max` bytes. */
export function counted(max: number) {
  let bytes = 0;
  const stream = new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      bytes += chunk.byteLength;
      if (bytes > max) controller.error(new TooBig());
      else controller.enqueue(chunk);
    },
  });
  return { stream, bytes: () => bytes };
}
export class TooBig extends Error {}

const PROBLEMS: Record<string, string> = {
  closed: "The Google window was closed. Please try again.",
  blocked:
    "Your browser blocked the Google window. Allow pop-ups for this page, then try again.",
  denied:
    "We need your permission in the Google window to see the photos you choose.",
  expired:
    "Google's permission has run out. Choose the same photos again, and we'll continue with the rest.",
  timeout: "Nothing was chosen in Google Photos. Please try again.",
  nothing: "You didn't choose any photos.",
  no_account: "This Google account doesn't use Google Photos.",
};
export const photosProblem = (code: string) =>
  PROBLEMS[code] ??
  "Something went wrong with Google Photos. Please try again.";

/** Google writes times as "3.5s". */
export const millis = (duration: string | undefined, otherwise: number) => {
  const seconds = Number.parseFloat(duration ?? "");
  return Number.isFinite(seconds) ? seconds * 1000 : otherwise;
};
