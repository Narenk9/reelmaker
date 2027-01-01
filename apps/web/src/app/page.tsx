import { redirect } from "next/navigation";
import { NOT_INVITED } from "@/lib/auth-messages";
import { isInvited } from "@/lib/invite";
import { signOut } from "./(auth)/actions";

/** Invited people go to their projects. Only the others see this page. */
export default async function Home() {
  if (await isInvited()) redirect("/projects");
  return (
    <main className="mx-auto flex max-w-sm flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">reelmaker</h1>
      <p>{NOT_INVITED}</p>
      <form action={signOut}>
        <button className="rounded-lg border p-3 font-medium">Sign out</button>
      </form>
    </main>
  );
}
