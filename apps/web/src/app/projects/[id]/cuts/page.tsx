import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { CutTapper } from "@/components/cut-tapper";
import type { SongHits } from "@/lib/cuts";
import { UUID } from "@/lib/projects";
import { signRead } from "@/lib/storage/sign";
import { createClient } from "@/lib/supabase/server";

export default async function Cuts({
  params,
}: PageProps<"/projects/[id]/cuts">) {
  const { id } = await params;
  if (!UUID.test(id)) notFound();
  const supabase = await createClient();
  const { data, error } = await supabase.rpc("song_hits", { project: id });
  if (error) throw new Error("Could not load the song", { cause: error });
  if (!data) redirect(`/projects/${id}`);
  const { preview, ...song } = data as SongHits & { preview: string };
  return (
    <>
      <Link href={`/projects/${id}`} className="self-start underline">
        Back to your project
      </Link>
      <CutTapper
        key={`${song.key} ${song.start}`}
        projectId={id}
        song={song}
        url={await signRead(preview)}
      />
    </>
  );
}
