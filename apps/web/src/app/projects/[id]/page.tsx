import { notFound } from "next/navigation";
import { AutoRefresh } from "@/components/auto-refresh";
import { DriveFolder } from "@/components/drive-import";
import { GooglePhotos } from "@/components/google-photos";
import { ReelMaker } from "@/components/reel-maker";
import { SongUpload } from "@/components/song-upload";
import { Uploader } from "@/components/uploader";
import { fileState } from "@/lib/files";
import { UUID } from "@/lib/projects";
import { leftOut } from "@/lib/reels";
import { createClient } from "@/lib/supabase/server";

export default async function Project({ params }: PageProps<"/projects/[id]">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const [project, media, audio] = await Promise.all([
    supabase
      .from("projects")
      .select(
        "title, status, error, progress, import, version:current_version_id",
      )
      .eq("id", id)
      .neq("status", "deleted")
      .maybeSingle(),
    supabase
      .from("media_items")
      .select("id, filename, status, error, source")
      .eq("project_id", id)
      .order("filename"),
    supabase
      .from("audio_sources")
      .select(
        "key:audio_key, title:platform_song_title, status, error, start:window_start_s, end:window_end_s, preview:preview_key, cuts:user_cuts",
      )
      .eq("project_id", id)
      .maybeSingle(),
  ]);
  const error = project.error ?? media.error ?? audio.error;
  if (error) throw new Error("Could not load the project", { cause: error });
  if (!project.data) notFound();

  const { title, status, progress, version } = project.data;
  const reel = version
    ? await supabase
        .from("edit_versions")
        .select(
          "duration:edl->duration, start:edl->music->start_s, key:edl->music->>audio_key",
        )
        .eq("id", version)
        .single()
    : null;
  if (reel?.error)
    throw new Error("Could not load the reel", { cause: reel.error });
  const song = audio.data;
  const statuses = media.data!.map((file) => file.status as string);
  const isPreparing = statuses.includes("uploaded");
  const isImporting = project.data.import?.state === "running";
  const notReady = isImporting
    ? "still_importing"
    : isPreparing
      ? "still_preparing"
      : !statuses.includes("ingested")
        ? "no_media"
        : song?.status !== "analyzed"
          ? song?.status === "uploaded"
            ? "no_song"
            : "add_song"
          : null;

  const samePart =
    song?.key === reel?.data?.key &&
    song?.start === Number(reel?.data?.start) &&
    song.end !== null;
  const saved = media.data!.map(({ id, filename, status, error, source }) => ({
    id,
    name: filename,
    state: fileState(status, error, source),
  }));
  return (
    <>
      <h1 className="text-2xl font-semibold break-words">{title}</h1>
      <Uploader projectId={id} saved={saved}>
        <DriveFolder projectId={id} last={project.data.import} />
        {process.env.GOOGLE_CLIENT_ID && (
          <GooglePhotos
            projectId={id}
            clientId={process.env.GOOGLE_CLIENT_ID}
          />
        )}
      </Uploader>
      <SongUpload projectId={id} song={song} />
      <ReelMaker
        projectId={id}
        status={status}
        error={project.data.error}
        progress={progress}
        notReady={notReady}
        note={leftOut(statuses)}
        reel={
          reel?.data
            ? {
                version,
                duration: Number(reel.data.duration),
                part: samePart ? song!.end! - song!.start! : 60,
                start: Number(reel.data.start),
                song: song?.key === reel.data.key ? song!.title : null,
              }
            : null
        }
      />
      {(isPreparing ||
        isImporting ||
        song?.status === "uploaded" ||
        status === "exporting") && <AutoRefresh />}
    </>
  );
}
