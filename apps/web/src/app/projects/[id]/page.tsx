import Link from "next/link";
import { notFound } from "next/navigation";
import { Uploader } from "@/components/uploader";
import { createClient } from "@/lib/supabase/server";

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

export default async function Project({ params }: PageProps<"/projects/[id]">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const [project, media] = await Promise.all([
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
  ]);
  const error = project.error ?? media.error;
  if (error) throw new Error("Could not load the project", { cause: error });
  if (!project.data) notFound();

  const saved = media.data!.map(({ id, filename, status }) => ({
    id,
    name: filename,
    state: status === "pending" ? "Not uploaded. Choose it again." : "Uploaded",
  }));
  return (
    <>
      <Link className="underline" href="/projects">
        Your reels
      </Link>
      <h1 className="text-2xl font-semibold break-words">
        {project.data.title}
      </h1>
      <Uploader projectId={id} saved={saved} />
    </>
  );
}
