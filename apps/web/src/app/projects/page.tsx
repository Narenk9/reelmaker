import Link from "next/link";
import { reelsLeftText, statusLabel } from "@/lib/projects";
import { createClient } from "@/lib/supabase/server";
import { signOut } from "../(auth)/actions";

export default async function Projects() {
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getClaims();
  const [projects, profile, left] = await Promise.all([
    supabase
      .from("projects")
      .select("id, title, status")
      .eq("owner_id", auth?.claims.sub ?? "")
      .neq("status", "deleted")
      .order("created_at", { ascending: false }),
    supabase
      .from("profiles")
      .select("quota_reels_month")
      .eq("id", auth?.claims.sub ?? "")
      .single(),
    supabase.rpc("reels_left"),
  ]);
  const error = projects.error ?? profile.error ?? left.error;
  if (error) throw new Error("Could not load your projects", { cause: error });

  return (
    <>
      <h1 className="text-2xl font-semibold">Your reels</h1>
      {left.data > 0 && (
        <Link
          href="/projects/new"
          className="rounded-lg bg-black p-3 text-center font-medium text-white"
        >
          New reel
        </Link>
      )}
      <p>{reelsLeftText(left.data, profile.data!.quota_reels_month)}</p>
      <ul className="flex flex-col gap-3">
        {projects.data!.map(({ id, title, status }) => (
          <li
            key={id}
            className="flex items-center justify-between gap-3 rounded-lg border p-3"
          >
            <Link
              className="min-w-0 break-words underline"
              href={`/projects/${id}`}
            >
              {title}
            </Link>
            <span className="shrink-0 rounded-full bg-neutral-200 px-3 py-1 text-sm text-black">
              {statusLabel(status)}
            </span>
          </li>
        ))}
      </ul>
      <form action={signOut}>
        <button className="rounded-lg border p-3 font-medium">Sign out</button>
      </form>
    </>
  );
}
