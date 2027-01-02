import { notFound } from "next/navigation";
import { AutoRefresh } from "@/components/auto-refresh";
import { CutsChoice } from "@/components/cut-tapper";
import { DriveFolder } from "@/components/drive-import";
import { GooglePhotos } from "@/components/google-photos";
import { CheckAndMake, FinishedReel } from "@/components/reel-maker";
import { SongPicker } from "@/components/song-picker";
import { SongUpload } from "@/components/song-upload";
import { CHECK, FILES, REEL } from "@/lib/steps";
import { StepByStep } from "@/components/steps";
import { Uploader } from "@/components/uploader";
import type { SongHits } from "@/lib/cuts";
import { aimAt, fileState, type Picture } from "@/lib/files";
import { UUID } from "@/lib/projects";
import { type Choices, leftOut, moreFiles, notInReel } from "@/lib/reels";
import type { ReelHits } from "@/lib/reels";
import type { Shot } from "@/lib/shots";
import { clock, type SongParts } from "@/lib/songs";
import { signRead } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

export default async function Project({ params }: PageProps<"/projects/[id]">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const [project, media, looks, order, audio, section, hits] =
    await Promise.all([
      supabase
        .from("projects")
        .select(
          "title, status, error, progress, import, version:current_version_id, made_from",
        )
        .eq("id", id)
        .neq("status", "deleted")
        .maybeSingle(),
      supabase
        .from("media_items")
        .select(
          "id, filename, status, error, source, kind, seconds:duration_s, left_out, created_at, place, trim_from, trim_to, sha256, width, height",
        )
        .eq("project_id", id),
      supabase
        .from("media_analyses")
        .select("sha256, focus:local->focus")
        .eq("project_id", id),
      supabase.rpc("file_order", { project: id }),
      supabase
        .from("audio_sources")
        .select(
          "key:audio_key, title:platform_song_title, status, error, start:window_start_s, end:window_end_s, preview:preview_key, cuts:user_cuts",
        )
        .eq("project_id", id)
        .maybeSingle(),
      supabase.rpc("song_section", { project: id }),
      supabase.rpc("song_hits", { project: id }),
    ]);
  const error =
    project.error ??
    media.error ??
    looks.error ??
    order.error ??
    audio.error ??
    section.error ??
    hits.error;
  if (error) throw new Error("Could not load the project", { cause: error });
  if (!project.data) notFound();

  const { title, status, progress, version } = project.data;
  const [reel, reelHits] = version
    ? await Promise.all([
        supabase
          .from("edit_versions")
          .select(
            "duration:edl->duration, start:edl->music->start_s, key:edl->music->>audio_key, slots:edl->slots, by:created_by, made:created_at",
          )
          .eq("id", version)
          .single(),
        supabase.rpc("reel_beats", { version }),
      ])
    : [null, null];
  const unread = reel?.error ?? reelHits?.error;
  if (unread) throw new Error("Could not load the reel", { cause: unread });
  const song = audio.data;
  const parts = section.data as (SongParts & { preview: string }) | null;
  const taps = hits.data as (SongHits & { preview: string }) | null;
  const url = parts && (await signRead(parts.preview));

  const places = new Map(
    (order.data as { id: string; place: number }[]).map((file) => [
      file.id,
      file.place,
    ]),
  );
  // The order in the reel. A file may have come between the two questions.
  const placeOf = ({ id }: { id: string }) => places.get(id) ?? Infinity;
  const files = media.data!.toSorted((a, b) =>
    placeOf(a) < placeOf(b) ? -1 : 1,
  );
  const statuses = files.map((file) => file.status as string);
  const made = Date.parse(reel?.data?.made ?? "");
  const inReel = new Set(
    ((reel?.data?.slots ?? []) as unknown as Shot[]).map(
      (slot) => slot.media_id,
    ),
  );
  const focus = new Map(
    looks.data!.map((one) => [
      one.sha256,
      one.focus as [number, number][] | null,
    ]),
  );
  const pictures: Picture[] = files
    .filter((file) => file.status === "ingested")
    .map(({ id, filename, kind, seconds, left_out, created_at, ...file }) => ({
      id,
      name: filename,
      seconds: kind === "video" ? Number(seconds) : null,
      leftOut: left_out,
      aim: aimAt(focus.get(file.sha256) ?? null, file.width, file.height),
      part:
        file.trim_from === null
          ? null
          : { from: file.trim_from, to: file.trim_to! },
      isNew: Date.parse(created_at ?? "") > made && !inReel.has(id),
    }));
  const chosen = pictures.filter((picture) => !picture.leftOut);
  const since = notInReel(
    (reel?.data && (project.data.made_from as Choices | null)) ?? null,
    {
      song:
        song?.status === "analyzed"
          ? { audio_key: song.key, start_s: song.start, cuts: song.cuts }
          : null,
      files: chosen.map((file) => file.id),
      parts: Object.fromEntries(
        chosen.flatMap(({ id, part }) =>
          part ? [[id, [part.from, part.to] as [number, number]]] : [],
        ),
      ),
    },
    inReel,
  );
  // The Check step has its own words for files that were added since.
  const added = new Set(
    reelHits?.data
      ? chosen.filter((one) => one.isNew).map((one) => one.id)
      : [],
  );
  const untold = since.files.filter((id) => !added.has(id));
  const isPreparing = statuses.includes("uploaded");
  const isImporting = project.data.import?.state === "running";
  const notReady = isImporting
    ? "still_importing"
    : isPreparing
      ? "still_preparing"
      : !chosen.length
        ? pictures.length
          ? "all_left_out"
          : "no_media"
        : song?.status !== "analyzed"
          ? song?.status === "uploaded"
            ? "no_song"
            : "add_song"
          : null;

  const samePart =
    song?.key === reel?.data?.key &&
    song?.start === Number(reel?.data?.start) &&
    song.end !== null;
  const songNote =
    song?.status === "analyzed" && song.start !== null
      ? `From ${clock(song.start)} to ${clock(song.end!)}`
      : "";
  return (
    <>
      <StepByStep
        title={title}
        hasReel={!!version}
        status={status}
        // Coming back, the user first sees how far a reel is, or that it failed.
        first={
          status === "exporting" || status === "failed"
            ? CHECK
            : version
              ? REEL
              : FILES
        }
        changes={[...moreFiles(since.files), ...since.others]}
        notes={[
          pictures.length
            ? `${chosen.length} of ${pictures.length} for the reel`
            : "",
          songNote,
          !song ? "" : song.cuts ? `${song.cuts.length} cuts` : "Automatic",
          "",
          "",
        ]}
      >
        <Uploader
          projectId={id}
          pictures={pictures}
          isSorted={files.some((file) => file.place !== null)}
          hasReel={!!version}
          saved={files.map(({ id, filename, status, error, source }) => ({
            id,
            name: filename,
            state: fileState(status, error, source),
          }))}
        >
          {process.env.GOOGLE_CLIENT_ID && (
            <GooglePhotos
              projectId={id}
              clientId={process.env.GOOGLE_CLIENT_ID}
            />
          )}
          <DriveFolder projectId={id} last={project.data.import} />
        </Uploader>
        <SongUpload projectId={id} song={song}>
          {parts && url && (
            <SongPicker
              key={parts.key}
              projectId={id}
              song={parts}
              url={url}
              hasCuts={!!song?.cuts}
            />
          )}
        </SongUpload>
        <div className="flex flex-col gap-5">
          <h2>Cuts</h2>
          {taps && url ? (
            <CutsChoice
              key={`${taps.key} ${taps.start}`}
              projectId={id}
              song={taps}
              url={url}
            />
          ) : (
            <p className="card">
              {song?.status === "uploaded"
                ? "Your song isn't ready yet."
                : "Add a song first."}
            </p>
          )}
        </div>
        <CheckAndMake
          projectId={id}
          status={status}
          error={project.data.error}
          progress={progress}
          notReady={notReady}
          note={leftOut(statuses)}
          pictures={chosen}
          song={song}
          hasReel={!!version}
          canEdit={!!reelHits?.data}
          edited={reel?.data?.by === "user"}
          changes={
            status === "exporting"
              ? []
              : [...moreFiles(untold), ...since.others]
          }
        />
        {reel?.data ? (
          <FinishedReel
            projectId={id}
            pictures={pictures}
            slots={reel.data.slots as unknown as Shot[]}
            hits={reelHits!.data as ReelHits | null}
            making={status === "exporting"}
            changes={since.others}
            reel={{
              version,
              duration: Number(reel.data.duration),
              part: samePart ? song!.end! - song!.start! : 60,
              start: Number(reel.data.start),
              song: song?.key === reel.data.key ? song!.title : null,
            }}
          />
        ) : null}
      </StepByStep>
      {(isPreparing ||
        isImporting ||
        song?.status === "uploaded" ||
        status === "exporting") && <AutoRefresh />}
    </>
  );
}
