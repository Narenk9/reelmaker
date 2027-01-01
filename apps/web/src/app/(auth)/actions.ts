"use server";

import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { authProblem } from "@/lib/auth-messages";
import { createClient } from "@/lib/supabase/server";

export async function signInWithGoogle() {
  // Next.js only runs an action when this header matches our own host.
  const origin = (await headers()).get("origin");
  const supabase = await createClient();
  const { data, error } = await supabase.auth.signInWithOAuth({
    provider: "google",
    options: { redirectTo: `${origin}/auth/callback` },
  });
  redirect(error ? "/sign-in?problem=failed" : data.url);
}

export async function emailLink(form: FormData) {
  const email = String(form.get("email") ?? "").trim();
  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithOtp({ email });
  redirect(
    error
      ? `/sign-in?problem=${authProblem(error.message, error.status)}`
      : "/sign-in?sent",
  );
}

export async function confirmLink(form: FormData) {
  const supabase = await createClient();
  const { error } = await supabase.auth.verifyOtp({
    type: "email",
    token_hash: String(form.get("token_hash") ?? ""),
  });
  redirect(error ? "/sign-in?problem=link" : "/");
}

export async function signOut() {
  const supabase = await createClient();
  await supabase.auth.signOut({ scope: "local" });
  redirect("/sign-in");
}
