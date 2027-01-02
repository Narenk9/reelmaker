import { createClient } from "@/lib/supabase/server";

const refuse = (status: number) => new Response(null, { status });

/**
 * The unfinished upload a request is about, or the response that refuses it.
 * It is read as the signed-in user, so nobody reaches another person's files.
 */
export async function pendingFile(request: Request) {
  const body: unknown = await request.json().catch(() => null);
  if (!body || typeof body !== "object") return { refused: refuse(400) };
  const key = "key" in body ? body.key : undefined;
  if (typeof key !== "string") return { refused: refuse(400) };

  const supabase = await createClient();
  const { data, error } = await supabase
    .from("media_items")
    .select("id, bytes")
    .eq("original_key", key)
    .eq("status", "pending")
    .neq("source", "photos") // Their size isn't known, and a link is for an exact size.
    .maybeSingle();
  if (error) throw new Error("Could not look up the upload", { cause: error });
  if (!data) return { refused: refuse(404) };
  return {
    supabase,
    body,
    id: data.id as string,
    file: { key, bytes: data.bytes as number },
  };
}

/** The same for a file chosen in Google Photos, which our server copies. */
export async function pendingPhoto(request: Request) {
  const body = (await request.json().catch(() => null)) as {
    key?: unknown;
    baseUrl?: unknown;
    token?: unknown;
  } | null;
  if (typeof body?.key !== "string") return { refused: refuse(400) };
  const supabase = await createClient();
  const { data, error } = await supabase
    .from("media_items")
    .select("id, kind, mime")
    .eq("original_key", body.key)
    .eq("status", "pending")
    .eq("source", "photos")
    .maybeSingle();
  if (error) throw new Error("Could not look up the photo", { cause: error });
  if (!data) return { refused: refuse(404) };
  return {
    supabase,
    body,
    key: body.key,
    id: data.id as string,
    kind: data.kind as string,
    mime: data.mime as string,
  };
}
