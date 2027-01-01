import { NOT_INVITED } from "@/lib/auth-messages";
import { createClient } from "@/lib/supabase/server";
import { signOut } from "./(auth)/actions";

export default async function Home() {
  const supabase = await createClient();
  const { data: invited, error } = await supabase.rpc("is_allowlisted");
  if (error) throw new Error("Could not check the invite", { cause: error });
  return (
    <main className="mx-auto flex max-w-sm flex-col gap-6 p-6">
      <h1 className="text-2xl font-semibold">reelmaker</h1>
      <p>{invited ? "You're signed in." : NOT_INVITED}</p>
      <form action={signOut}>
        <button className="rounded-lg border p-3 font-medium">Sign out</button>
      </form>
    </main>
  );
}
