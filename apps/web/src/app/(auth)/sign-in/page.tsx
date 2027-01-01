import { authMessage } from "@/lib/auth-messages";
import { emailLink, signInWithGoogle } from "../actions";

export default async function SignIn({ searchParams }: PageProps<"/sign-in">) {
  const params = await searchParams;
  const problem = authMessage(params.problem);
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center gap-6 p-6">
      <h1 className="text-2xl font-semibold">reelmaker</h1>
      {problem && <p role="alert">{problem}</p>}
      {"sent" in params && (
        <p role="status">Check your email for a sign-in link.</p>
      )}
      <form action={signInWithGoogle}>
        <button className="w-full rounded-lg bg-black p-3 font-medium text-white">
          Continue with Google
        </button>
      </form>
      <form action={emailLink} className="flex flex-col gap-3">
        <label className="flex flex-col gap-1">
          Email
          <input
            className="rounded-lg border p-3"
            type="email"
            name="email"
            autoComplete="email"
            required
          />
        </label>
        <button className="w-full rounded-lg border p-3 font-medium">
          Email me a link
        </button>
      </form>
    </main>
  );
}
