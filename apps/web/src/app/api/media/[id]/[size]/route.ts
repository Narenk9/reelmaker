import { UUID } from "@/lib/projects";
import { LINK_SECONDS, signRead } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

const KEYS = { small: "thumb_key", large: "proxy_key" } as const;

/** Sends the browser to a picture of a file, or to its working copy to look at it. */
export async function GET(
  _: Request,
  { params }: RouteContext<"/api/media/[id]/[size]">,
) {
  const { id, size } = await params;
  if (!UUID.test(id) || !Object.hasOwn(KEYS, size))
    return new Response(null, { status: 404 });
  const supabase = await createClient();
  // The access rules show only the user's own files.
  const { data, error } = await supabase
    .from("media_items")
    .select("thumb_key, proxy_key")
    .eq("id", id)
    .maybeSingle();
  if (error) throw new Error("Could not look up the file", { cause: error });
  const key = data?.[KEYS[size as keyof typeof KEYS]];
  if (!key) return new Response(null, { status: 404 });
  return new Response(null, {
    status: 307,
    headers: {
      Location: await signRead(key),
      // For less time than the link works, so that a page with many pictures asks only once.
      "Cache-Control": `private, max-age=${LINK_SECONDS / 3}`,
    },
  });
}
