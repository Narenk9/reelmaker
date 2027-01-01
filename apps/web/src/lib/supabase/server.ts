import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { cookieOptions, supabaseEnv } from "./env";

/** Supabase as the signed-in user. Create one per request. */
export async function createClient() {
  const store = await cookies();
  return createServerClient(...supabaseEnv(), {
    cookieOptions,
    cookies: {
      getAll: () => store.getAll(),
      setAll(items) {
        try {
          for (const { name, value, options } of items)
            store.set(name, value, options);
        } catch {
          // Server Components can't write cookies. proxy.ts refreshes the session instead.
        }
      },
    },
  });
}
