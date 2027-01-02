import { useEffect } from "react";

/** While `text` is set, asks before the user leaves the page, which would stop something. */
export function useLeaveWarning(text: string | null) {
  useEffect(() => {
    if (!text) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    // Links inside the app don't cause that event.
    const ask = (event: MouseEvent) => {
      const link = (event.target as Element).closest("a");
      if (!link || link.target || link.pathname.startsWith("/api/")) return;
      if (confirm(text)) return;
      event.preventDefault();
      event.stopPropagation();
    };
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", ask, true);
    return () => {
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", ask, true);
    };
  }, [text]);
}
