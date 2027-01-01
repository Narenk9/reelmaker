import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";
import { createClient } from "@/lib/supabase/server";

/**
 * Where the emailed link lands. It carries a one-time token rather than a PKCE
 * code, so it also works when the phone's email app opens it in another browser.
 */
export async function GET(request: NextRequest) {
  const token_hash = request.nextUrl.searchParams.get("token_hash") ?? "";
  const supabase = await createClient();
  const { error } = await supabase.auth.verifyOtp({
    type: "email",
    token_hash,
  });
  redirect(error ? "/sign-in?problem=link" : "/");
}
