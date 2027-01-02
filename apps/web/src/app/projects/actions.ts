"use server";

import type { EditOps } from "@reelmaker/schemas";
import type { Part } from "@/lib/files";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { parseFolder } from "@/lib/drive";
import { projectProblem } from "@/lib/projects";
import { hasArrived, signRead, signWhole } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

export async function createProject(form: FormData) {
  const supabase = await createClient();
  const { data: id, error } = await supabase.rpc("create_project", {
    title: String(form.get("title") ?? ""),
    consent: form.has("permission") && form.has("adult"),
  });
  if (!error) redirect(`/projects/${id}`);
  if (error.message === "not_invited") redirect("/");
  if (!projectProblem(error.message)) {
    throw new Error("Could not create the project", { cause: error });
  }
  redirect(`/projects/new?problem=${error.message}`);
}

export type ChosenFile = { name: string; type: string; bytes: number };
export type FileAnswer = { id: string; key: string } | { problem: string };

/** Registers chosen files. The answers come back in the same order. */
export async function addFiles(
  project: string,
  files: ChosenFile[],
): Promise<FileAnswer[]> {
  const supabase = await createClient();
  const { data, error } = await supabase.rpc("add_media", { project, files });
  if (error) throw new Error("Could not add the files", { cause: error });
  return data;
}

/** Takes a file that is unfinished or can't be used off the list. Returns whether it is gone. */
export async function removeFile(media: string): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("remove_upload", { media });
  return !error;
}

/** Leaves a file out of the next reel, or takes it back. Returns whether that worked. */
export async function leaveOut(media: string, out: boolean): Promise<boolean> {
  const supabase = await createClient();
  const { data, error } = await supabase
    .rpc("leave_out", { media, out_of_reel: out })
    .then(async (answer) =>
      answer.error
        ? answer
        : supabase
            .from("media_items")
            .select("project_id")
            .eq("id", media)
            .single(),
    );
  if (error) return false;
  revalidatePath(`/projects/${data.project_id}`);
  return true;
}

/** Moves a file to just before another one, or to the end. Returns whether that worked. */
export async function placeFile(
  project: string,
  media: string,
  before: string | null,
): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("place_file", { media, before });
  if (error) console.error("Could not move the file", error);
  revalidatePath(`/projects/${project}`);
  return !error;
}

/** Chooses the part of a video the reel may use, or null for all. Returns whether that worked. */
export async function trimVideo(
  project: string,
  media: string,
  part: Part | null,
): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("trim_video", {
    media,
    from_s: part?.from ?? null,
    to_s: part?.to ?? null,
  });
  if (error) console.error("Could not trim the video", error);
  revalidatePath(`/projects/${project}`);
  return !error;
}

/** Puts all files back in the order they were taken. Returns whether that worked. */
export async function sortByTime(project: string): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("sort_by_time", { project });
  if (error) console.error("Could not sort the files", error);
  revalidatePath(`/projects/${project}`);
  return !error;
}

const SONG_PROBLEMS = ["rights_required", "bad_title", "empty", "too_big"];

/** Registers the project's song, and returns a link to store it. */
export async function startSong(
  project: string,
  song: { title: string; rights: boolean; filename: string; bytes: number },
): Promise<{ key: string; url: string } | { problem: string }> {
  const supabase = await createClient();
  const { data: key, error } = await supabase.rpc("start_song", {
    project,
    ...song,
  });
  if (!error) return { key, url: await signWhole({ key, bytes: song.bytes }) };
  if (SONG_PROBLEMS.includes(error.message)) return { problem: error.message };
  throw new Error("Could not add the song", { cause: error });
}

/**
 * Makes a stored song the project's song, and queues its analysis.
 * Returns false if the file isn't all there. Safe to repeat.
 */
export async function finishSong(
  project: string,
  key: string,
): Promise<boolean> {
  const supabase = await createClient();
  const { data: upload, error } = await supabase
    .from("song_uploads")
    .select("bytes")
    .eq("audio_key", key)
    .maybeSingle();
  if (error) throw new Error("Could not look up the song", { cause: error });
  if (upload && !(await hasArrived({ key, bytes: upload.bytes }))) return false;
  // Without an upload, an earlier try may have got through. The database knows.
  const finish = await supabase.rpc("finish_song", { project, key });
  if (finish.error)
    throw new Error("Could not finish the song", { cause: finish.error });
  return true;
}

/** Saves which part of the song the reel uses. Returns whether that worked. */
export async function chooseSection(
  project: string,
  key: string,
  start: number,
): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("choose_section", {
    project,
    key,
    start_s: start,
  });
  if (error) console.error("Could not save the part", error);
  // Also if the song was replaced in the meantime. The page then shows the new one.
  revalidatePath(`/projects/${project}`);
  return !error;
}

/** A new link to play the user's song, or null if it was replaced. */
export async function songLink(key: string): Promise<string | null> {
  const supabase = await createClient();
  const { data, error } = await supabase
    .from("audio_sources")
    .select("preview_key")
    .eq("audio_key", key)
    .maybeSingle();
  if (error) throw new Error("Could not look up the song", { cause: error });
  return data?.preview_key ? signRead(data.preview_key) : null;
}

/**
 * Saves the cuts the user tapped, or null for automatic cuts. They are refused if the song
 * or its part has changed. It doesn't throw, so that the user's cuts aren't lost.
 */
export async function chooseCuts(
  project: string,
  key: string,
  start: number,
  cuts: number[] | null,
): Promise<"saved" | "changed" | "failed"> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("choose_cuts", {
    project,
    key,
    start_s: start,
    cuts,
  });
  if (error?.message === "not_found") return "changed";
  if (error) {
    console.error("Could not save the cuts", error);
    return "failed";
  }
  revalidatePath(`/projects/${project}`);
  return "saved";
}

const REEL_PROBLEMS = [
  "still_importing",
  "still_preparing",
  "no_song",
  "no_media",
];

/** Asks for the reel. Returns the code of a problem, if any. */
export async function makeReel(project: string): Promise<string | null> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("make_reel", { project });
  revalidatePath(`/projects/${project}`);
  if (!error) return null;
  if (REEL_PROBLEMS.includes(error.message)) return error.message;
  throw new Error("Could not ask for the reel", { cause: error });
}

/** Asks for the reel with changes to single shots. Returns the code of a problem, if any. */
export async function editReel(
  project: string,
  version: string,
  ops: EditOps,
): Promise<string | null> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("edit_reel", { project, version, ops });
  revalidatePath(`/projects/${project}`);
  if (!error) return null;
  if (["reel_changed", "song_changed", "bad_edit"].includes(error.message))
    return error.message;
  throw new Error("Could not change the reel", { cause: error });
}

/** Starts copying a shared Google Drive folder. Returns the code of a problem, if any. */
export async function importDrive(
  project: string,
  link: string,
): Promise<string | null> {
  const found = parseFolder(link);
  if (!found) return "bad_link";
  const supabase = await createClient();
  const { error } = await supabase.rpc("import_drive", {
    project,
    folder: found.folder,
    resource_key: found.resourceKey,
  });
  revalidatePath(`/projects/${project}`);
  // If another import is running, the page now shows that one.
  if (!error || error.message === "already_importing") return null;
  if (error.message === "bad_link") return error.message;
  throw new Error("Could not start the import", { cause: error });
}

export type PhotoAnswer = FileAnswer | { id: string; done: true };

/** Registers files chosen in Google Photos. The answers come back in the same order. */
export async function addPhotos(
  project: string,
  files: { name: string; type: string; ref: string; time: string | null }[],
): Promise<PhotoAnswer[]> {
  const supabase = await createClient();
  const { data, error } = await supabase.rpc("add_photos", { project, files });
  if (error) throw new Error("Could not add the photos", { cause: error });
  return data;
}
