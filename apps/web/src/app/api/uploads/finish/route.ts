import { pendingFile } from "@/lib/storage/pending";
import { hasArrived } from "@/lib/storage/sign";

/** Marks one upload as finished, once all of it is in storage. */
export async function POST(request: Request) {
  const pending = await pendingFile(request);
  if (pending.refused) return pending.refused;
  if (!(await hasArrived(pending.file)))
    return new Response(null, { status: 409 });
  const { error } = await pending.supabase.rpc("finish_upload", {
    media: pending.id,
  });
  if (error) throw new Error("Could not finish the upload", { cause: error });
  return new Response(null, { status: 204 });
}
