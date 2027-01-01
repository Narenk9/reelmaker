import Link from "next/link";
import { SubmitButton } from "@/components/submit-button";
import { projectProblem } from "@/lib/projects";
import { createClient } from "@/lib/supabase/server";
import { createProject } from "../actions";

export default async function NewProject({
  searchParams,
}: PageProps<"/projects/new">) {
  const problem = projectProblem((await searchParams).problem);
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getClaims();
  const { data: profile, error } = await supabase
    .from("profiles")
    .select("consented_at")
    .eq("id", auth?.claims.sub ?? "")
    .single();
  if (error) throw new Error("Could not load your profile", { cause: error });

  return (
    <>
      <h1 className="text-2xl font-semibold">New reel</h1>
      {problem && <p role="alert">{problem}</p>}
      <form action={createProject} className="flex flex-col gap-6">
        <label className="flex flex-col gap-1">
          Name
          <input
            className="rounded-lg border p-3"
            name="title"
            maxLength={100}
            required
          />
        </label>
        {!profile.consented_at && (
          <fieldset className="flex flex-col gap-4">
            <legend className="mb-4 text-lg font-semibold">
              Before you add photos and videos
            </legend>
            <label className="flex items-start gap-3">
              <input
                className="mt-1 size-5 shrink-0"
                type="checkbox"
                name="permission"
                required
              />
              <span>
                I have permission to use these photos and videos from the people
                in them. For anyone under 18, I have a parent’s or guardian’s
                permission.
              </span>
            </label>
            <label className="flex items-start gap-3">
              <input
                className="mt-1 size-5 shrink-0"
                type="checkbox"
                name="adult"
                required
              />
              <span>I’m 18 or older.</span>
            </label>
            <p>
              Your files are private and are deleted 7 days after you last work
              on this project.{" "}
              <Link className="underline" href="/privacy" target="_blank">
                Read the privacy page.
              </Link>
            </p>
          </fieldset>
        )}
        <SubmitButton>
          {profile.consented_at ? "Create" : "Agree and continue"}
        </SubmitButton>
      </form>
    </>
  );
}
