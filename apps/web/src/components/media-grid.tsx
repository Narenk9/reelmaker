"use client";

import { closestCenter, DndContext } from "@dnd-kit/core";
import {
  rectSortingStrategy,
  SortableContext,
  useSortable,
} from "@dnd-kit/sortable";
import {
  type ReactNode,
  startTransition,
  useEffect,
  useOptimistic,
  useRef,
  useState,
} from "react";
import { leaveOut, placeFile, trimVideo } from "@/app/projects/actions";
import { insideGrid, useHold } from "@/components/dragging";
import { Icon } from "@/components/icon";
import { Trimmer } from "@/components/trimmer";
import { useSteps } from "@/components/steps";
import {
  type Kind,
  movedBefore,
  moveFile,
  ofKind,
  type Picture,
} from "@/lib/files";
import { clock } from "@/lib/songs";

export const picture = (id: string, size: "small" | "large") =>
  `/api/media/${id}/${size}`;

type Change = (all: Picture[]) => Picture[];

/** Changes files. The pictures show it before it is saved. */
export function useFiles(pictures: Picture[]) {
  const { save } = useSteps();
  const [shown, change] = useOptimistic(pictures, (all, next: Change) =>
    next(all),
  );
  const [failed, setFailed] = useState(false);

  function apply(what: string, next: Change, request: Promise<boolean>) {
    setFailed(false);
    // Outside the transition, so that no reel can be asked for until this is saved.
    const saved = save(what, request).catch(() => false);
    startTransition(async () => {
      change(next);
      if (!(await saved)) setFailed(true);
    });
  }
  const toggle = ({ id, leftOut }: Picture) =>
    apply(
      `leave out ${id}`,
      (all) =>
        all.map((one) => (one.id === id ? { ...one, leftOut: !leftOut } : one)),
      leaveOut(id, !leftOut),
    );
  return { shown, toggle, apply, failed };
}

/** A card that can be held and dragged to another place. */
function Card({
  id,
  disabled,
  children,
}: {
  id: string;
  disabled: boolean;
  children: ReactNode;
}) {
  const { listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id, disabled });
  return (
    <li
      ref={setNodeRef}
      {...listeners}
      style={{
        transform: transform
          ? `translate(${transform.x}px, ${transform.y}px) scale(${isDragging ? 1.08 : 1})`
          : undefined,
        transition,
      }}
      className={`group relative aspect-square overflow-hidden rounded-lg bg-tint ${disabled ? "" : "touch-manipulation select-none [-webkit-touch-callout:none]"} ${isDragging ? "z-20 cursor-grabbing opacity-90 shadow-2xl" : ""}`}
    >
      {children}
    </li>
  );
}

/**
 * Photos and videos as square pictures. Each can be looked at, and left out of the reel. In
 * `projectId`, if given, they can also be moved, and videos trimmed.
 */
export function MediaGrid({
  pictures,
  kind = "All",
  projectId,
}: {
  pictures: Picture[];
  kind?: Kind;
  projectId?: string;
}) {
  const { shown: all, toggle, apply, failed } = useFiles(pictures);
  const shown = ofKind(all, kind);
  const { sensors, pickedUpRef, noClick } = useHold();
  const [open, setOpen] = useState<string | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const at = shown.findIndex(({ id }) => id === open);
  const big = shown[at];

  // Such as the last one that was left out, when it is taken back.
  const isGone = open !== null && !big;
  useEffect(() => {
    if (isGone) dialog.current!.close();
  }, [isGone]);
  function place(id: string, over: string) {
    if (!projectId || id === over) return;
    const before = movedBefore(all, shown, id, over);
    apply(
      `place ${id}`,
      (files) => moveFile(files, id, before),
      placeFile(projectId, id, before),
    );
  }
  const look = (by: number) =>
    setOpen(shown[(at + by + shown.length) % shown.length]!.id);

  return (
    <>
      {failed && (
        <p role="alert">We couldn&apos;t save that. Please try again.</p>
      )}
      <DndContext
        id={`files${projectId ?? ""}`}
        sensors={sensors}
        collisionDetection={closestCenter}
        modifiers={[insideGrid]}
        autoScroll={{ threshold: { x: 0, y: 0.2 } }}
        onDragStart={() => {
          pickedUpRef.current = true;
        }}
        onDragEnd={({ active, over }) => {
          if (over) place(String(active.id), String(over.id));
        }}
      >
        <SortableContext items={shown} strategy={rectSortingStrategy}>
          <ul
            {...noClick}
            className="grid grid-cols-3 gap-1 sm:grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] sm:gap-1.5"
          >
            {shown.map((one) => (
              <Card key={one.id} id={one.id} disabled={!projectId}>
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
                    draggable={false}
                    loading="lazy"
                    decoding="async"
                    className={`size-full object-cover transition motion-safe:group-hover:scale-105 ${one.leftOut ? "opacity-25 grayscale" : ""}`}
                  />
                </button>
                {one.seconds !== null && !one.leftOut && (
                  <span className="pointer-events-none absolute right-1.5 bottom-1 rounded bg-black/60 px-1 text-xs font-bold text-white">
                    {one.part && (
                      <Icon
                        name="cut"
                        className="mr-1 inline size-3 align-[-1px]"
                      />
                    )}
                    {clock(
                      one.part ? one.part.to - one.part.from : one.seconds,
                    )}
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
              </Card>
            ))}
          </ul>
        </SortableContext>
      </DndContext>
      <dialog
        ref={dialog}
        aria-label="Look at a file"
        onClose={() => setOpen(null)}
        onKeyDown={({ key, target }) => {
          if (target instanceof HTMLVideoElement) return;
          if (key === "ArrowLeft") look(-1);
          if (key === "ArrowRight") look(1);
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
            {failed && (
              <p role="alert">We couldn&apos;t save that. Please try again.</p>
            )}
            {projectId && big.seconds !== null ? (
              <Trimmer
                key={big.id}
                id={big.id}
                name={big.name}
                seconds={big.seconds}
                part={big.part ?? null}
                onTrim={(part) =>
                  apply(
                    `trim ${big.id}`,
                    (files) =>
                      files.map((one) =>
                        one.id === big.id ? { ...one, part } : one,
                      ),
                    trimVideo(projectId, big.id, part),
                  )
                }
              />
            ) : big.seconds !== null ? (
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
                className="h-[50dvh] w-full rounded-xl bg-deep object-contain"
              />
            )}
            {projectId && shown.length > 1 && (
              <div className="flex flex-wrap items-center gap-2">
                <p className="mr-1 font-bold">
                  Place {at + 1} of {shown.length}
                </p>
                {(
                  [
                    ["First", 0],
                    ["Earlier", at - 1],
                    ["Later", at + 1],
                    ["Last", shown.length - 1],
                  ] as const
                ).map(([name, to]) => (
                  <button
                    key={name}
                    className="chip disabled:opacity-40 disabled:hover:border-line"
                    disabled={to === at || !shown[to]}
                    onClick={() => place(big.id, shown[to]!.id)}
                  >
                    {name}
                  </button>
                ))}
              </div>
            )}
            <div className="grid grid-cols-2 gap-2 sm:flex sm:justify-between">
              <button className="btn" onClick={() => look(-1)}>
                Previous
              </button>
              <button
                className="btn-main order-first col-span-2 sm:order-none"
                onClick={() => toggle(big)}
              >
                {big.leftOut ? "Use in the reel" : "Leave out"}
              </button>
              <button className="btn" onClick={() => look(1)}>
                Next
              </button>
            </div>
          </div>
        )}
      </dialog>
    </>
  );
}
