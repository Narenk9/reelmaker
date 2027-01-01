import { pendingFile } from "@/lib/storage/pending";
import { signUpload } from "@/lib/storage/sign";

/** Gives the browser a link for the next step of one upload. */
export async function POST(request: Request) {
  const pending = await pendingFile(request);
  if (pending.refused) return pending.refused;
  const url = await signUpload(pending.file, pending.body);
  return url ? Response.json({ url }) : new Response(null, { status: 400 });
}
