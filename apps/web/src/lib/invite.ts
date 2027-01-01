import { createClient } from "@/lib/supabase/server";

/** For showing the right page. The database itself refuses anyone uninvited. */
export async function isInvited(): Promise<boolean> {
  const supabase = await createClient();
  const { data, error } = await supabase.rpc("is_allowlisted");
  if (error) throw new Error("Could not check the invite", { cause: error });
  return data;
}
