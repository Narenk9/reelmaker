import { authMessage } from "@/lib/auth-messages";
import { emailLink, signInWithGoogle } from "../actions";

export default async function SignIn({ searchParams }: PageProps<"/sign-in">) {
  const params = await searchParams;
  const problem = authMessage(params.problem);
  return (
    <div className="grid min-h-dvh place-items-center bg-deep p-4">
      <main className="flex w-full max-w-md flex-col gap-6 rounded-3xl bg-white p-6 sm:p-10">
        <div>
          <h1 className="text-4xl">reelmaker</h1>
          <p className="mt-2 text-soft">
            Turns your trip into a one-minute reel, cut to one song.
          </p>
        </div>
        {problem && <p role="alert">{problem}</p>}
        {"sent" in params && (
          <p role="status">Check your email for a sign-in link.</p>
        )}
        <form action={signInWithGoogle}>
          <button className="btn-main w-full">Continue with Google</button>
        </form>
        <form action={emailLink} className="flex flex-col gap-3">
          <label className="flex flex-col gap-1 font-semibold">
            Email
            <input
              className="field"
              type="email"
              name="email"
              autoComplete="email"
              required
            />
          </label>
          <button className="btn w-full">Email me a link</button>
        </form>
      </main>
    </div>
  );
}
