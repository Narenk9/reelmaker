import { counted, openPicked, TooBig } from "@/lib/photos";
import { pendingPhoto } from "@/lib/storage/pending";
import { remove, storeStream } from "@/lib/storage/sign";

export const maxDuration = 300; // Seconds, the most that our host allows.
const MAX_COPY_MS = 285_000; // Early enough to still give an answer.
const MAX_BYTES = 4 * 1024 ** 3; // As for the whole project, which the database checks.

const answer = (problem: string, status: number) =>
  Response.json({ problem }, { status });

/**
 * Copies one file from Google Photos to private storage, so that it doesn't pass through the
 * user's phone. The Google token is used for this one request and never stored or logged.
 */
export async function POST(request: Request) {
  const pending = await pendingPhoto(request);
  if (pending.refused) return pending.refused;
  const { baseUrl, token } = pending.body;
  if (typeof baseUrl !== "string" || typeof token !== "string" || !token)
    return new Response(null, { status: 400 });

  const isVideo = pending.kind === "video";
  const late = AbortSignal.timeout(MAX_COPY_MS);
  const signal = AbortSignal.any([request.signal, late]);
  const picked = await openPicked(baseUrl, isVideo, token, signal);
  if ("problem" in picked) {
    const status = { bad_address: 400, expired: 401, refused: 422, busy: 503 };
    return answer(picked.problem, status[picked.problem]);
  }

  const counter = counted(MAX_BYTES);
  try {
    await storeStream(
      pending.key,
      picked.body.pipeThrough(counter.stream),
      pending.mime,
      signal,
    );
  } catch (error) {
    if (error instanceof TooBig) {
      await pending.supabase.rpc("remove_upload", { media: pending.id });
      return answer("too_big", 413);
    }
    // Another try would take as long again.
    return late.aborted ? answer("too_long", 422) : answer("busy", 503);
  }
  const { data: fits, error } = await pending.supabase.rpc("finish_photo", {
    media: pending.id,
    size: counter.bytes(),
  });
  // Not found: removed from the list meanwhile, or finished by another request.
  if (fits === false || error?.message === "not_found") {
    const row = await pending.supabase
      .from("media_items")
      .select("id")
      .eq("id", pending.id)
      .maybeSingle();
    if (!row.error && !row.data) await remove(pending.key);
    return error ? new Response(null, { status: 404 }) : answer("too_big", 413);
  }
  if (error) throw new Error("Could not finish the photo", { cause: error });
  return new Response(null, { status: 204 });
}
