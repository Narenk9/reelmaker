"use server";

import { redirect } from "next/navigation";
import { projectProblem } from "@/lib/projects";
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

/** Takes an unfinished file off the list. Returns whether it is gone. */
export async function removeFile(media: string): Promise<boolean> {
  const supabase = await createClient();
  const { error } = await supabase.rpc("remove_upload", { media });
  return !error;
}
