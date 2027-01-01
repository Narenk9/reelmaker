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
