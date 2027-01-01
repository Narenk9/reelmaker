import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { SongPicker } from "@/components/song-picker";
import { UUID } from "@/lib/projects";
import type { SongParts } from "@/lib/songs";
import { signRead } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

export default async function SongPart({
  params,
}: PageProps<"/projects/[id]/song">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const [{ data, error }, saved] = await Promise.all([
    supabase.rpc("song_section", { project: id }),
    supabase
      .from("audio_sources")
      .select("user_cuts")
      .eq("project_id", id)
      .maybeSingle(),
  ]);
  if (saved.error)
    throw new Error("Could not load the cuts", { cause: saved.error });
  if (error) throw new Error("Could not load the song", { cause: error });
  if (!data) redirect(`/projects/${id}`);
  const { preview, ...song } = data as SongParts & { preview: string };
  return (
    <>
      <Link href={`/projects/${id}`} className="self-start underline">
        Back to your project
      </Link>
      <SongPicker
        key={song.key}
        projectId={id}
        song={song}
        url={await signRead(preview)}
        hasCuts={!!saved.data?.user_cuts}
      />
    </>
  );
}
