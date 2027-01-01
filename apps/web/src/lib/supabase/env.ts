// Read at run time on the server, so one image works in every environment.
export function supabaseEnv(): [url: string, key: string] {
  const { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } = process.env;
  if (!SUPABASE_URL || !SUPABASE_PUBLISHABLE_KEY) {
    throw new Error(
      "Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY (see .env.example)",
    );
  }
  return [SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY];
}

// No page script needs the session, so none can read it.
export const cookieOptions = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
};
