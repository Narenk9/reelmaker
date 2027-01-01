import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { isInvited } from "@/lib/invite";

export default async function ProjectsLayout({
  children,
}: {
  children: ReactNode;
}) {
  if (!(await isInvited())) redirect("/");
  return (
    <main className="mx-auto flex max-w-sm flex-col gap-6 p-6">{children}</main>
  );
}
