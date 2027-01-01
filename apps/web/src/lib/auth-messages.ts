export const NOT_INVITED = "Ask the owner for an invite.";

const MESSAGES = {
  not_invited: NOT_INVITED,
  link: "That link has expired or was already used. Ask for a new one.",
  wait: "Please wait a minute before asking for another link.",
  failed: "Something went wrong. Please try again.",
};
export type AuthProblem = keyof typeof MESSAGES;

/** Turns an error from Supabase Auth into a problem the sign-in page can explain. */
export function authProblem(
  message: string | null | undefined,
  status?: number,
): AuthProblem {
  // The sign-up hook in the database refuses with exactly this word.
  if (message?.includes("not_invited")) return "not_invited";
  return status === 429 ? "wait" : "failed";
}

export function authMessage(problem: unknown): string | undefined {
  return typeof problem === "string" && Object.hasOwn(MESSAGES, problem)
    ? MESSAGES[problem as AuthProblem]
    : undefined;
}
