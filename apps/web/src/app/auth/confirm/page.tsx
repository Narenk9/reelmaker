import { confirmLink } from "../../(auth)/actions";

/**
 * Where the emailed link lands. Email scanners open links too, and each link
 * works once, so only the button uses it up. The link carries a token rather
 * than a PKCE code, so it also works when it opens in another browser.
 */
export default async function Confirm({
  searchParams,
}: PageProps<"/auth/confirm">) {
  const { token_hash } = await searchParams;
  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center gap-6 p-6">
      <h1 className="text-2xl font-semibold">reelmaker</h1>
      <form action={confirmLink}>
        <input type="hidden" name="token_hash" value={token_hash ?? ""} />
        <button className="w-full rounded-lg bg-black p-3 font-medium text-white">
          Sign in
        </button>
      </form>
    </main>
  );
}
