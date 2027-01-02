"use client";

import {
  startTransition,
  useEffect,
  useOptimistic,
  useRef,
  useState,
} from "react";
import { leaveOut } from "@/app/projects/actions";
import { Icon } from "@/components/icon";
import { useSteps } from "@/components/steps";
import type { Picture } from "@/lib/files";
import { clock } from "@/lib/songs";

export const picture = (id: string, size: "small" | "large") =>
  `/api/media/${id}/${size}`;

/** Leaves files out and takes them back. The pictures show it before it is saved. */
export function useLeaveOut(pictures: Picture[]) {
  const { save } = useSteps();
  const [shown, change] = useOptimistic(
    pictures,
    (all, { id, leftOut }: { id: string; leftOut: boolean }) =>
      all.map((one) => (one.id === id ? { ...one, leftOut } : one)),
  );
  const [failed, setFailed] = useState(false);

  function toggle({ id, leftOut }: Picture) {
    setFailed(false);
    // Outside the transition, so that no reel can be asked for until this is saved.
    const saved = save(leaveOut(id, !leftOut)).catch(() => false);
    startTransition(async () => {
      change({ id, leftOut: !leftOut });
      if (!(await saved)) setFailed(true);
    });
  }
  return { shown, toggle, failed };
}

/** Photos and videos as square pictures. Each can be looked at, and left out of the reel. */
export function MediaGrid({ pictures }: { pictures: Picture[] }) {
  const { shown, toggle, failed } = useLeaveOut(pictures);
  const [open, setOpen] = useState<string | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const at = shown.findIndex(({ id }) => id === open);
  const big = shown[at];

  // Such as the last one that was left out, when it is taken back.
  const isGone = open !== null && !big;
  useEffect(() => {
    if (isGone) dialog.current!.close();
  }, [isGone]);
  const move = (by: number) =>
    setOpen(shown[(at + by + shown.length) % shown.length]!.id);

  return (
    <>
      {failed && (
        <p role="alert">We couldn&apos;t save that. Please try again.</p>
      )}
      <ul className="grid grid-cols-3 gap-1 sm:grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] sm:gap-1.5">
        {shown.map((one) => (
          <li
            key={one.id}
            className="group relative aspect-square overflow-hidden rounded-lg bg-tint"
          >
            <button
              aria-label={`Look at ${one.name}`}
              className="size-full -outline-offset-3"
              onClick={() => {
                setOpen(one.id);
                dialog.current!.showModal();
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
              <img
                src={picture(one.id, "small")}
                alt=""
                loading="lazy"
                decoding="async"
                className={`size-full object-cover transition motion-safe:group-hover:scale-105 ${one.leftOut ? "opacity-25 grayscale" : ""}`}
              />
            </button>
            {one.seconds !== null && !one.leftOut && (
              <span className="pointer-events-none absolute right-1.5 bottom-1 rounded bg-black/60 px-1 text-xs font-bold text-white">
                {clock(one.seconds)}
              </span>
            )}
            {one.leftOut && (
              <span className="pointer-events-none absolute inset-x-0 bottom-0 bg-white/90 py-0.5 text-center text-xs font-bold">
                Left out
              </span>
            )}
            <button
              role="checkbox"
              aria-checked={!one.leftOut}
              aria-label={`Use ${one.name} in the reel`}
              onClick={() => toggle(one)}
              className="absolute top-0 left-0 grid size-11 place-items-center -outline-offset-3"
            >
              <span
                className={`grid size-6 place-items-center rounded-full border-2 border-white text-white shadow ${one.leftOut ? "bg-black/40" : "bg-main"}`}
              >
                {!one.leftOut && <Icon name="check" className="size-3.5" />}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <dialog
        ref={dialog}
        aria-label="Look at a file"
        onClose={() => setOpen(null)}
        onKeyDown={({ key, target }) => {
          if (target instanceof HTMLVideoElement) return;
          if (key === "ArrowLeft") move(-1);
          if (key === "ArrowRight") move(1);
        }}
        className="m-auto w-[min(94vw,56rem)] rounded-2xl p-4 backdrop:bg-deep/80"
      >
        {big && (
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between gap-3">
              <p className="min-w-0 truncate text-sm text-soft">{big.name}</p>
              <button
                aria-label="Close"
                className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-tint"
                onClick={() => dialog.current!.close()}
              >
                <Icon name="close" />
              </button>
            </div>
            {big.seconds !== null ? (
              <video
                key={big.id}
                src={picture(big.id, "large")}
                poster={picture(big.id, "small")}
                aria-label={big.name}
                controls
                autoPlay
                playsInline
                className="h-[60dvh] w-full rounded-xl bg-deep object-contain"
              />
            ) : (
              // eslint-disable-next-line @next/next/no-img-element -- As above.
              <img
                key={big.id}
                src={picture(big.id, "large")}
                alt={big.name}
                className="h-[60dvh] w-full rounded-xl bg-deep object-contain"
              />
            )}
            <div className="grid grid-cols-2 gap-2 sm:flex sm:justify-between">
              <button className="btn" onClick={() => move(-1)}>
                Previous
              </button>
              <button
                className="btn-main order-first col-span-2 sm:order-none"
                onClick={() => toggle(big)}
              >
                {big.leftOut ? "Use in the reel" : "Leave out"}
              </button>
              <button className="btn" onClick={() => move(1)}>
                Next
              </button>
            </div>
          </div>
        )}
      </dialog>
    </>
  );
}
