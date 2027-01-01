import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";
import { authProblem } from "@/lib/auth-messages";
import { createClient } from "@/lib/supabase/server";

/** Where Google sign-in returns, with either a code or an error. */
export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const code = params.get("code");
  if (!code)
    redirect(
      `/sign-in?problem=${authProblem(params.get("error_description"))}`,
    );

  const supabase = await createClient();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  redirect(error ? "/sign-in?problem=failed" : "/");
}
