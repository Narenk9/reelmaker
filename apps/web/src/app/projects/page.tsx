import Link from "next/link";
import { Page } from "@/components/page";
import { reelsLeftText, statusLabel } from "@/lib/projects";
import { createClient } from "@/lib/supabase/server";
import { signOut } from "../(auth)/actions";

export default async function Projects() {
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getClaims();
  const [projects, profile, left] = await Promise.all([
    supabase
      .from("projects")
      .select("id, title, status, media_items(id)")
      .eq("owner_id", auth?.claims.sub ?? "")
      .neq("status", "deleted")
      .eq("media_items.status", "ingested")
      .order("place", { referencedTable: "media_items" })
      .order("captured_at", { referencedTable: "media_items" })
      .limit(1, { referencedTable: "media_items" })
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
    <Page wide>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1>Your reels</h1>
          <p className="text-soft">
            {reelsLeftText(left.data, profile.data!.quota_reels_month)}
          </p>
        </div>
        {left.data > 0 && (
          <Link href="/projects/new" className="btn-main">
            New reel
          </Link>
        )}
      </div>
      <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {projects.data!.map(({ id, title, status, media_items: [cover] }) => (
          <li key={id}>
            <Link
              href={`/projects/${id}`}
              className="group flex flex-col gap-2"
            >
              <span className="relative block aspect-[4/5] overflow-hidden rounded-2xl bg-tint">
                {cover && (
                  // eslint-disable-next-line @next/next/no-img-element -- It is small already, and private.
                  <img
                    src={`/api/media/${cover.id}/small`}
                    alt=""
                    className="size-full object-cover transition motion-safe:group-hover:scale-105"
                  />
                )}
                <span className="absolute bottom-2 left-2 rounded-full bg-white px-3 py-1 text-sm font-semibold">
                  {statusLabel(status)}
                </span>
              </span>
              <span className="font-bold break-words group-hover:underline">
                {title}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <form action={signOut}>
        <button className="btn">Sign out</button>
      </form>
    </Page>
  );
}
