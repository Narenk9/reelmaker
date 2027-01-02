import { redirect } from "next/navigation";
import { NOT_INVITED } from "@/lib/auth-messages";
import { Page } from "@/components/page";
import { isInvited } from "@/lib/invite";
import { signOut } from "./(auth)/actions";

/** Invited people go to their projects. Only the others see this page. */
export default async function Home() {
  if (await isInvited()) redirect("/projects");
  return (
    <Page>
      <p>{NOT_INVITED}</p>
      <form action={signOut}>
        <button className="btn">Sign out</button>
      </form>
    </Page>
  );
}
