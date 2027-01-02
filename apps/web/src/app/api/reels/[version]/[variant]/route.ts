import { UUID } from "@/lib/projects";
import { fileName, VARIANTS, type Variant } from "@/lib/reels";
import { signRead } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

/** Sends the browser to a finished video. With `?save`, it is stored as a file. */
export async function GET(
  request: Request,
  { params }: RouteContext<"/api/reels/[version]/[variant]">,
) {
  const { version, variant } = await params;
  if (!UUID.test(version) || !VARIANTS.includes(variant as Variant))
    return new Response(null, { status: 404 });
  const supabase = await createClient();
  // The access rules show only the user's own videos.
  const { data, error } = await supabase
    .from("renders")
    .select("video_key, edit_versions!inner(projects!project_id!inner(title))")
    .eq("edit_version_id", version)
    .eq("variant", variant)
    .eq("kind", "final")
    .eq("status", "done")
    .maybeSingle();
  if (error) throw new Error("Could not look up the video", { cause: error });
  if (!data) return new Response(null, { status: 404 });

  const { title } = (
    data.edit_versions as unknown as { projects: { title: string } }
  ).projects;
  const save = new URL(request.url).searchParams.has("save");
  const url = await signRead(
    data.video_key,
    save ? fileName(title, variant as Variant) : undefined,
  );
  return new Response(null, {
    status: 307,
    headers: { Location: url, "Cache-Control": "no-store" },
  });
}
