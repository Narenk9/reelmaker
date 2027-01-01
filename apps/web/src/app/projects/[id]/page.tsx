import { notFound } from "next/navigation";
import { SongUpload } from "@/components/song-upload";
import { Uploader } from "@/components/uploader";
import { UUID } from "@/lib/projects";
import { NOT_UPLOADED, UPLOADED } from "@/lib/uploads";
import { createClient } from "@/lib/supabase/server";

export default async function Project({ params }: PageProps<"/projects/[id]">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const [project, media, audio] = await Promise.all([
    supabase
      .from("projects")
      .select("title")
      .eq("id", id)
      .neq("status", "deleted")
      .maybeSingle(),
    supabase
      .from("media_items")
      .select("id, filename, status")
      .eq("project_id", id)
      .order("filename"),
    supabase
      .from("audio_sources")
      .select(
        "title:platform_song_title, status, error, start:window_start_s, end:window_end_s, preview:preview_key, cuts:user_cuts",
      )
      .eq("project_id", id)
      .maybeSingle(),
  ]);
  const error = project.error ?? media.error ?? audio.error;
  if (error) throw new Error("Could not load the project", { cause: error });
  if (!project.data) notFound();

  const saved = media.data!.map(({ id, filename, status }) => ({
    id,
    name: filename,
    state: status === "pending" ? NOT_UPLOADED : UPLOADED,
  }));
  return (
    <>
      <h1 className="text-2xl font-semibold break-words">
        {project.data.title}
      </h1>
      <Uploader projectId={id} saved={saved} />
      <SongUpload projectId={id} song={audio.data} />
    </>
  );
}
