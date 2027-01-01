"use server";

import { redirect } from "next/navigation";
import { projectProblem } from "@/lib/projects";
import { createClient } from "@/lib/supabase/server";

export async function createProject(form: FormData) {
  const supabase = await createClient();
  const { error } = await supabase.rpc("create_project", {
    title: String(form.get("title") ?? ""),
    consent: form.has("permission") && form.has("adult"),
  });
  if (!error) redirect("/projects");
  if (error.message === "not_invited") redirect("/");
  if (!projectProblem(error.message)) {
    throw new Error("Could not create the project", { cause: error });
  }
  redirect(`/projects/new?problem=${error.message}`);
}
