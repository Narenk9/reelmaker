import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { isInvited } from "@/lib/invite";

export default async function ProjectsLayout({
  children,
}: {
  children: ReactNode;
}) {
  if (!(await isInvited())) redirect("/");
  return children;
}
