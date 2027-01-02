"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect } from "react";

/**
 * Brings the page up to date. Without a connection it does nothing, because Next would then
 * load the whole page again, which ends running uploads.
 */
export function useRefresh() {
  const router = useRouter();
  return useCallback(async () => {
    if (!navigator.onLine) return;
    const answer = await fetch("/health", { cache: "no-store" }).catch(
      () => null,
    );
    if (answer?.ok) router.refresh();
  }, [router]);
}

/** Keeps the page up to date while the server is working on something. */
export function AutoRefresh() {
  const refresh = useRefresh();
  useEffect(() => {
    const look = () => {
      if (!document.hidden) void refresh();
    };
    const timer = setInterval(look, 3000);
    document.addEventListener("visibilitychange", look);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", look);
    };
  }, [refresh]);
  return null;
}
