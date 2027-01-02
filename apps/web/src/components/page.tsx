import type { ReactNode } from "react";

/** A simple page, with the app's name on top. */
export function Page({
  children,
  wide,
}: {
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <>
      <header className="bg-deep px-6 py-3 text-lg font-extrabold text-white">
        reelmaker
      </header>
      <main
        className={`mx-auto flex flex-col gap-6 p-6 md:py-10 ${wide ? "max-w-5xl" : "max-w-md"}`}
      >
        {children}
      </main>
    </>
  );
}
