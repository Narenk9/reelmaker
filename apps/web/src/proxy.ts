import { createServerClient } from "@supabase/ssr";
import { type NextRequest, NextResponse } from "next/server";
import { cookieOptions, supabaseEnv } from "@/lib/supabase/env";

// Everything else needs a signed-in user. Whether they are invited is checked
// in the database, so a revoked invite takes effect at once.
const PUBLIC = ["/sign-in", "/privacy", "/auth/confirm", "/auth/callback"];

/** Keeps the session fresh and sends signed-out visitors to the sign-in page. */
export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });
  const supabase = createServerClient(...supabaseEnv(), {
    cookieOptions,
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(items, headers) {
        for (const { name, value } of items) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of items)
          response.cookies.set(name, value, options);
        for (const [name, value] of Object.entries(headers))
          response.headers.set(name, value);
      },
    },
  });

  // getClaims verifies the token. getSession would trust whatever the cookie says.
  const { data } = await supabase.auth.getClaims();
  if (data?.claims || PUBLIC.includes(request.nextUrl.pathname))
    return response;

  // Code can't follow a redirect to a sign-in page, so it gets a plain answer.
  if (request.nextUrl.pathname.startsWith("/api/"))
    return new NextResponse(null, { status: 401 });

  const redirect = NextResponse.redirect(new URL("/sign-in", request.url));
  for (const cookie of response.cookies.getAll()) redirect.cookies.set(cookie);
  redirect.headers.set("cache-control", "private, no-store");
  return redirect;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|health$).*)"],
};
