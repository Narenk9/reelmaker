"use client";

import {
  closestCenter,
  type CollisionDetection,
  DndContext,
  DragOverlay,
  type DragOverEvent,
  pointerWithin,
  useDraggable,
  useDroppable,
  type DragEndEvent,
  type Modifier,
  TouchSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import {
  rectSortingStrategy,
  SortableContext,
  useSortable,
  type AnimateLayoutChanges,
  defaultAnimateLayoutChanges,
} from "@dnd-kit/sortable";
import {
  type CSSProperties,
  type ComponentProps,
  type MouseEvent,
  type ReactNode,
  useEffect,
  useMemo,
  useRef,
  useState,
  useTransition,
} from "react";
import { createPortal } from "react-dom";
import { editReel } from "@/app/projects/actions";
import { Icon } from "@/components/icon";
import { MediaGrid, picture, useLeaveOut } from "@/components/media-grid";
import { useSteps } from "@/components/steps";
import { useLeaveWarning } from "@/components/use-leave-warning";
import { clock } from "@/lib/songs";
import { HOLD_MS, HoldMouseSensor } from "@/lib/hold-mouse-sensor";
import type { Picture } from "@/lib/files";
import { type ReelHits, reelProblem } from "@/lib/reels";
import {
  applyOp,
  type EditOp,
  fillGaps,
  hitFrames,
  insertAt,
  isFull,
  isSame,
  lengthsOf,
  moveTo,
  othersFor,
  seconds,
  type Shot,
  stretch,
  swap,
  withFills,
} from "@/lib/shots";
import { CHECK } from "@/lib/steps";

const inSeconds = (time: number) => `${time.toFixed(1)} s`;

/** Otherwise a shot dragged past the edge makes the page longer, which then scrolls on. */
const insideGrid: Modifier = ({
  transform,
  draggingNodeRect: shot,
  containerNodeRect: grid,
}) => {
  if (!shot || !grid) return transform;
  const within = (by: number, least: number, most: number) =>
    Math.min(Math.max(by, least), most);
  return {
    ...transform,
    x: within(transform.x, grid.left - shot.left, grid.right - shot.right),
    y: within(transform.y, grid.top - shot.top, grid.bottom - shot.bottom),
  };
};

const GAP = "gap";
const GRID = "grid";
const ROW = "row";
const FILE = "file:";
const fileOf = (id: string | number) =>
  String(id).startsWith(FILE) ? String(id).slice(FILE.length) : null;

/** A shot goes to the nearest place. A file goes where the pointer is, if that is in the grid. */
const underPointer: CollisionDetection = (args) => {
  const places = args.droppableContainers.filter(
    ({ id }) => id !== GRID && id !== ROW,
  );
  const among = { ...args, droppableContainers: places };
  if (!fileOf(args.active.id)) return closestCenter(among);
  const under = pointerWithin(args).map(({ id }) => id);
  if (!under.includes(GRID) || under.includes(ROW)) return [];
  const on = pointerWithin(among);
  return on.length ? on : closestCenter(among);
};

/** The cards also slide when a gap opens for a file. */
const animateLayoutChanges: AnimateLayoutChanges = (args) =>
  (!!args.active && !!fileOf(args.active.id)) ||
  defaultAnimateLayoutChanges(args);

/** The shots of a reel. Changes are shown at once, and made together when the user asks. */
export function ShotEditor({
  projectId,
  version,
  start,
  slots,
  hits,
  pictures,
  making,
}: {
  projectId: string;
  version: string;
  /** Where the reel starts in the song. */
  start: number;
  slots: Shot[];
  hits: ReelHits;
  pictures: Picture[];
  making: boolean;
}) {
  const { go, saving, setUnmade } = useSteps();
  const { shown: files, toggle, failed: notSaved } = useLeaveOut(pictures);
  // Each is one change for the user, `about` one shot.
  const [edits, setEdits] = useState<{ about: string; ops: EditOp[] }[]>([]);
  // Left out here, and maybe never in the stored reel.
  const [tookOut, setTookOut] = useState<string[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [noFit, setNoFit] = useState(false);
  // A file for a full reel, until the user has chosen which shot makes room.
  const [full, setFull] = useState<{ file: Picture; position: number }>();
  const fullDialog = useRef<HTMLDialogElement>(null);
  // A file that is dragged in: which one, and where it would go.
  const [coming, setComing] = useState<{ id: string; at: number | null }>();
  const [looking, setLooking] = useState<string | null>(null);
  const fileDialog = useRef<HTMLDialogElement>(null);
  const sensors = useSensors(
    useSensor(HoldMouseSensor, { activationConstraint: { distance: 8 } }),
    // A finger holds first, because without that it scrolls.
    useSensor(TouchSensor, {
      activationConstraint: { delay: HOLD_MS, tolerance: 8 },
    }),
  );
  // Letting go of a card that was picked up is no click on it.
  const pickedUp = useRef(false);
  const [asking, startAsking] = useTransition();
  const dialog = useRef<HTMLDialogElement>(null);

  const lengths = useMemo(() => lengthsOf(pictures), [pictures]);
  const frames = useMemo(
    () => hitFrames(hits.hits, start, hits.downbeats),
    [hits, start],
  );
  const apply = (from: Shot[], changes: EditOp[]) =>
    changes.reduce((now, op) => applyOp(now, op, lengths, frames) ?? now, from);
  const ops = edits.flatMap((edit) => edit.ops);
  const mine = apply(slots, ops);
  const { ops: fills, missing } = fillGaps(mine, files);
  const shots = apply(mine, fills);

  const byId = new Map(files.map((file) => [file.id, file]));
  const before = new Map(slots.map((slot) => [slot.id, slot]));
  const touched = new Set([
    ...edits.map(({ about }) => about),
    ...fills.map(({ slot }) => slot),
  ]);
  const known = new Set([...slots.map((slot) => slot.media_id), ...tookOut]);
  const gone = files.filter((file) => file.leftOut && known.has(file.id));
  // A shot can be moved there and back.
  const isEdited =
    shots.length !== slots.length ||
    shots.some((one, n) => !isSame(one, slots[n]));
  const changes = (isEdited ? edits.length + fills.length : 0) + missing;
  const shot = shots.find(({ id }) => id === open);
  const file = shot && byId.get(shot.media_id);

  const used = new Set(shots.map((one) => one.media_id));
  const unused = files
    .filter((one) => !one.leftOut && !used.has(one.id))
    .sort((a, b) => Number(b.isNew ?? false) - Number(a.isNew ?? false));
  const looked = byId.get(looking ?? "");
  const gap = coming?.at ?? null;
  const cards = shots.map(({ id }) => id);
  if (gap !== null) cards.splice(gap, 0, GAP);

  const unmade = changes > 0 && !making;
  useEffect(() => {
    setUnmade(unmade);
    return () => setUnmade(false);
  }, [unmade, setUnmade]);
  useLeaveWarning(
    edits.length && unmade
      ? "Your changes aren't in the reel yet. Leave without them?"
      : null,
  );

  function leave(file: Picture) {
    setTookOut((ids) => [...ids, file.id]);
    toggle(file);
  }

  /** In a full reel the user first chooses which shot goes `out`. */
  function putIn(file: Picture, position: number, out?: string) {
    if (!out && isFull(shots, frames)) {
      setFull({ file, position });
      fullDialog.current!.showModal();
      return;
    }
    const op = insertAt(shots, newId(), file, position, out);
    if (applyOp(shots, op, lengths, frames)) change(op, op.slot);
    else setNoFit(true);
  }

  function newId() {
    const taken = [...slots, ...shots, ...mine].map(({ id }) => id);
    const numbers = taken.map((id) => Number(/^n(\d+)$/.exec(id)?.[1] ?? 0));
    return `n${Math.max(...numbers) + 1}`;
  }

  /** Keeps a gap open where a file that is dragged in would go. */
  function over({ active, over }: DragOverEvent) {
    const id = fileOf(active.id);
    if (!id || over?.id === GAP) return;
    const to = over ? shots.findIndex((one) => one.id === over.id) : -1;
    if (to < 0) return setComing({ id, at: null });
    // The gap goes to the place of the card it is dragged over.
    setComing({ id, at: gap !== null && to >= gap ? to + 1 : to });
  }

  function drop({ active, over }: DragEndEvent) {
    setComing(undefined);
    const coming = byId.get(fileOf(active.id) ?? "");
    if (coming) {
      if (gap !== null && over) putIn(coming, gap);
      return;
    }
    if (!over || over.id === active.id) return;
    const position = shots.findIndex(({ id }) => id === over.id);
    const op = moveTo(shots, String(active.id), position);
    if (applyOp(shots, op, lengths, frames)) change(op, op.slot);
    else setNoFit(true);
  }

  function change(op: EditOp, about: string) {
    setProblem(null);
    setNoFit(false);
    const last = edits.at(-1)?.ops.at(-1);
    const earlier = edits.slice(0, -1);
    const base = apply(
      slots,
      earlier.flatMap((edit) => edit.ops),
    );
    // Sliding along a video, or moving a shot again, counts as one change.
    const again =
      last?.slot === op.slot &&
      (op.op === "replace_slot"
        ? last.op === op.op && last.media_id === op.media_id
        : op.op === "move_slot" &&
          last.op === op.op &&
          edits.at(-1)!.ops.length === 1 &&
          !!applyOp(base, op, lengths, frames));
    setEdits([
      ...(again ? earlier : edits),
      { about, ops: withFills(shots, mine, op, fills, lengths, frames) },
    ]);
  }

  const make = () =>
    startAsking(async () => {
      const code = await editReel(projectId, version, [...ops, ...fills]).catch(
        () => "failed",
      );
      setProblem(code);
      if (!code) go(CHECK);
    });

  const noClick = {
    onPointerDownCapture: () => {
      pickedUp.current = false;
    },
    onClickCapture: (event: MouseEvent) => {
      // A click with the keyboard has no `detail`.
      if (!pickedUp.current || !event.detail) return;
      event.preventDefault();
      event.stopPropagation();
    },
  };

  return (
    <>
      <div>
        <h3 className="text-xl font-bold">Shots in this reel</h3>
        <p className="text-soft">
          Hold a shot and drag it to another place. Click it to change it, or
          untick it to leave it out.
        </p>
      </div>
      {notSaved && (
        <p role="alert">We couldn&apos;t save that. Please try again.</p>
      )}
      {problem && <p role="alert">{reelProblem(problem)}</p>}
      {noFit && (
        <p role="alert">
          That place doesn&apos;t work. A video would be too short for its new
          place, or a photo would show twice in a row.
        </p>
      )}
      {changes > 0 && !making && (
        <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-deep p-3 pl-5 text-white">
          <p role="status">
            {missing
              ? "There is no other file to fill the gap. Add more, or make a new, shorter reel."
              : changes === 1
                ? "1 change"
                : `${changes} changes`}
          </p>
          <div className="flex gap-3">
            {edits.length > 0 && (
              <button
                className="min-h-11 px-3 font-bold underline"
                onClick={() => setEdits(edits.slice(0, -1))}
              >
                Undo
              </button>
            )}
            {missing ? (
              <button className="btn-main" onClick={() => go(CHECK)}>
                Go to Check
              </button>
            ) : (
              <button
                className="btn-main"
                disabled={asking || saving}
                onClick={make}
              >
                Make the reel again
              </button>
            )}
          </div>
        </div>
      )}
      <DndContext
        id="shots"
        sensors={sensors}
        collisionDetection={underPointer}
        modifiers={coming ? [] : [insideGrid]}
        autoScroll={{ threshold: { x: 0, y: 0.2 } }}
        onDragStart={({ active }) => {
          pickedUp.current = true;
          setNoFit(false);
          const id = fileOf(active.id);
          if (id) setComing({ id, at: null });
        }}
        onDragOver={over}
        onDragEnd={drop}
        onDragCancel={() => setComing(undefined)}
      >
        <SortableContext items={cards} strategy={rectSortingStrategy}>
          <Shots
            inert={making}
            {...noClick}
            className={`grid grid-cols-3 gap-1 sm:grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] sm:gap-1.5 ${making ? "opacity-50" : ""}`}
          >
            {cards.map((id) => {
              if (id === GAP) return <Gap key={id} />;
              const n = shots.findIndex((one) => one.id === id);
              const one = shots[n]!;
              const used = byId.get(one.media_id);
              return (
                <Movable
                  key={one.id}
                  id={one.id}
                  changed={
                    touched.has(one.id) && !isSame(one, before.get(one.id))
                  }
                >
                  <button
                    aria-label={`Change shot ${n + 1}`}
                    className="size-full -outline-offset-3"
                    onClick={() => {
                      setOpen(one.id);
                      dialog.current!.showModal();
                    }}
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
                    <img
                      src={picture(one.media_id, "small")}
                      alt=""
                      loading="lazy"
                      decoding="async"
                      draggable={false}
                      className={`size-full object-cover ${used?.leftOut ? "opacity-25 grayscale" : ""}`}
                    />
                  </button>
                  <span className="pointer-events-none absolute right-1.5 bottom-1 rounded bg-black/60 px-1 text-xs font-bold text-white">
                    {inSeconds(seconds(one))}
                  </span>
                  {used && (
                    <button
                      role="checkbox"
                      aria-checked={!used.leftOut}
                      aria-label={`Keep shot ${n + 1}`}
                      onClick={() => leave(used)}
                      className="absolute top-0 left-0 grid size-11 place-items-center -outline-offset-3"
                    >
                      <span
                        className={`grid size-6 place-items-center rounded-full border-2 border-white text-white shadow ${used.leftOut ? "bg-black/40" : "bg-main"}`}
                      >
                        {!used.leftOut && (
                          <Icon name="check" className="size-3.5" />
                        )}
                      </span>
                    </button>
                  )}
                </Movable>
              );
            })}
          </Shots>
        </SortableContext>
        {unused.length > 0 && !making && (
          <Row
            {...noClick}
            className="sticky -bottom-6 z-10 -mx-4 flex flex-col gap-2 border-t border-line bg-white px-4 pt-3 pb-4 md:mx-0 md:px-0"
          >
            <h4 className="font-bold">
              Not in the reel yet{" "}
              <span className="font-normal text-soft">
                Hold one and drag it between two shots, or click it.
              </span>
            </h4>
            <ul className="flex gap-1.5 overflow-x-auto p-1">
              {unused.map((one) => (
                <Unused
                  key={one.id}
                  file={one}
                  onLook={() => {
                    setLooking(one.id);
                    fileDialog.current!.showModal();
                  }}
                />
              ))}
            </ul>
          </Row>
        )}
        {/* Not inside the steps: they are shifted sideways, and would shift it too. */}
        {coming &&
          createPortal(
            <DragOverlay dropAnimation={null}>
              {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
              <img
                src={picture(coming.id, "small")}
                alt=""
                className="size-full rounded-lg object-cover opacity-90 shadow-2xl"
              />
            </DragOverlay>,
            document.body,
          )}
      </DndContext>
      {gone.length > 0 && (
        <div className="flex flex-col gap-2">
          <h3 className="text-xl font-bold">Left out</h3>
          <p className="text-soft">Tick one to take it back.</p>
          <MediaGrid pictures={gone} />
        </div>
      )}
      <dialog
        ref={fileDialog}
        aria-label="Put a file into the reel"
        className="m-auto w-[min(94vw,30rem)] rounded-2xl p-4 backdrop:bg-deep/80 md:p-6"
      >
        {looked && (
          <div className="flex flex-col gap-4">
            <h3 className="text-xl font-bold">Put it into the reel</h3>
            {/* eslint-disable-next-line @next/next/no-img-element -- It is private. */}
            <img
              src={picture(looked.id, "small")}
              alt={looked.name}
              className="max-h-[45dvh] w-full rounded-xl bg-deep object-contain"
            />
            <p>You can then move it with Earlier and Later.</p>
            <div className="flex flex-wrap gap-2">
              {[
                { name: "First", position: 0 },
                { name: "Last", position: shots.length },
              ].map(({ name, position }) => (
                <button
                  key={name}
                  className="btn-main"
                  onClick={() => {
                    fileDialog.current!.close();
                    putIn(looked, position);
                  }}
                >
                  {name}
                </button>
              ))}
              <button
                className="btn"
                onClick={() => fileDialog.current!.close()}
              >
                Close
              </button>
            </div>
          </div>
        )}
      </dialog>
      <dialog
        ref={fullDialog}
        aria-label="Choose which shot to take out"
        onClose={(event) => {
          if (!event.currentTarget.open) setFull(undefined);
        }}
        className="m-auto w-[min(94vw,52rem)] rounded-2xl p-4 backdrop:bg-deep/80 md:p-6"
      >
        {full && (
          <div className="flex flex-col gap-4">
            <div className="flex items-center gap-4">
              {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
              <img
                src={picture(full.file.id, "small")}
                alt={full.file.name}
                className="size-20 shrink-0 rounded-lg object-cover"
              />
              <div>
                <h3 className="text-xl font-bold">Your reel is full</h3>
                <p>Which shot should make room for this one?</p>
              </div>
            </div>
            <ul className="grid max-h-[55dvh] grid-cols-4 gap-1.5 overflow-y-auto p-1 sm:grid-cols-6">
              {shots.map((one, n) => {
                const op = insertAt(
                  shots,
                  "n0",
                  full.file,
                  full.position,
                  one.id,
                );
                return (
                  <li key={one.id} className="relative aspect-square">
                    <button
                      aria-label={`Take out shot ${n + 1}`}
                      disabled={!applyOp(shots, op, lengths, frames)}
                      className="size-full overflow-hidden rounded-lg bg-tint hover:ring-3 hover:ring-main disabled:opacity-25"
                      onClick={() => {
                        fullDialog.current!.close();
                        putIn(full.file, full.position, one.id);
                      }}
                    >
                      {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
                      <img
                        src={picture(one.media_id, "small")}
                        alt=""
                        loading="lazy"
                        className="size-full object-cover"
                      />
                    </button>
                    <span className="pointer-events-none absolute right-1 bottom-1 rounded bg-black/60 px-1 text-xs font-bold text-white">
                      {n + 1}
                    </span>
                  </li>
                );
              })}
            </ul>
            <button
              className="btn self-start"
              onClick={() => fullDialog.current!.close()}
            >
              Cancel
            </button>
          </div>
        )}
      </dialog>
      <dialog
        ref={dialog}
        aria-label="Change a shot"
        onClose={(event) => {
          // This can come late, when another shot is open already.
          if (!event.currentTarget.open) setOpen(null);
        }}
        className="m-auto w-[min(94vw,52rem)] rounded-2xl p-4 backdrop:bg-deep/80 md:p-6"
      >
        {shot && file && (
          <OneShot
            key={shot.id}
            shot={shot}
            number={shots.indexOf(shot) + 1}
            file={file}
            files={files}
            shots={shots}
            stretched={(longer) =>
              stretch(shots, shot.id, longer, lengths, frames)
            }
            onChange={(op) => change(op, shot.id)}
            moved={(position) => {
              const op = moveTo(shots, shot.id, position);
              return applyOp(shots, op, lengths, frames) && op;
            }}
            onLeaveOut={() => {
              leave(file);
              dialog.current!.close();
            }}
            onClose={() => dialog.current!.close()}
          />
        )}
      </dialog>
    </>
  );
}

/** The grid. Files can only be dropped into it, not beside it. */
function Shots(props: ComponentProps<"ol">) {
  const { setNodeRef } = useDroppable({ id: GRID });
  return <ol ref={setNodeRef} {...props} />;
}

/** The files that aren't in the reel. It covers a part of the grid, so that they are close. */
function Row(props: ComponentProps<"div">) {
  const { setNodeRef } = useDroppable({ id: ROW });
  return <div ref={setNodeRef} {...props} />;
}

/** A file to drag into the grid. */
function Unused({ file, onLook }: { file: Picture; onLook: () => void }) {
  const { listeners, setNodeRef, isDragging } = useDraggable({
    id: FILE + file.id,
  });
  return (
    <li
      ref={setNodeRef}
      {...listeners}
      className={`relative size-20 shrink-0 cursor-grab touch-manipulation overflow-hidden rounded-lg bg-tint select-none [-webkit-touch-callout:none] md:size-24 ${isDragging ? "opacity-30" : ""}`}
    >
      <button
        aria-label={`Put ${file.name} into the reel`}
        className="size-full -outline-offset-3"
        onClick={onLook}
      >
        {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
        <img
          src={picture(file.id, "small")}
          alt=""
          loading="lazy"
          decoding="async"
          draggable={false}
          className="size-full object-cover"
        />
      </button>
      {file.isNew && (
        <span className="pointer-events-none absolute top-1 left-1 rounded bg-main px-1 text-xs font-bold text-white">
          New
        </span>
      )}
      {file.seconds !== null && (
        <span className="pointer-events-none absolute right-1 bottom-1 rounded bg-black/60 px-1 text-xs font-bold text-white">
          {clock(file.seconds)}
        </span>
      )}
    </li>
  );
}

/** Where a file would go that is dragged in. */
function Gap() {
  const { setNodeRef } = useSortable({ id: GAP });
  return (
    <li
      ref={setNodeRef}
      className="aspect-square rounded-lg border-3 border-dashed border-main bg-tint"
    />
  );
}

/** A place in the grid. While one is dragged, the others make room. */
function Movable({
  id,
  changed,
  children,
}: {
  id: string;
  changed: boolean;
  children: ReactNode;
}) {
  const { listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id, animateLayoutChanges });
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
      className={`relative aspect-square cursor-grab touch-manipulation overflow-hidden rounded-lg bg-tint select-none [-webkit-touch-callout:none] ${changed ? "ring-3 ring-main" : ""} ${isDragging ? "z-20 cursor-grabbing opacity-90 shadow-2xl" : ""}`}
    >
      {children}
    </li>
  );
}

function OneShot({
  shot,
  number,
  file,
  files,
  shots,
  stretched,
  moved,
  onChange,
  onLeaveOut,
  onClose,
}: {
  shot: Shot;
  number: number;
  file: Picture;
  files: Picture[];
  shots: Shot[];
  stretched: (longer: boolean) => ReturnType<typeof stretch>;
  /** The change that puts it at a position, or null if it can't be there. */
  moved: (position: number) => EditOp | null;
  onChange: (op: EditOp) => void;
  onLeaveOut: () => void;
  onClose: () => void;
}) {
  const [swapping, setSwapping] = useState(false);
  const length = seconds(shot);
  const longer = stretched(true);
  const shorter = stretched(false);
  const lost = longer ? shots.length - longer.shots.length : 0;
  const room = file.seconds === null ? 0 : file.seconds - length;
  const used = new Set(shots.map((one) => one.media_id));
  const others = othersFor(shots, shot, files);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-xl font-bold">
          {swapping
            ? "Choose what to show instead"
            : `Shot ${number} of ${shots.length}`}
        </h3>
        <button
          aria-label="Close"
          className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-tint"
          onClick={onClose}
        >
          <Icon name="close" />
        </button>
      </div>
      {swapping ? (
        <>
          <ul className="grid max-h-[60dvh] grid-cols-3 gap-1.5 overflow-y-auto p-1 sm:grid-cols-5">
            {others.map((one) => (
              <li key={one.id} className="relative aspect-square">
                <button
                  aria-label={`Show ${one.name}`}
                  className="size-full overflow-hidden rounded-lg bg-tint"
                  onClick={() => {
                    onChange(swap(shots, shot, one));
                    setSwapping(false);
                  }}
                >
                  {/* eslint-disable-next-line @next/next/no-img-element -- It is small already, and private. */}
                  <img
                    src={picture(one.id, "small")}
                    alt=""
                    loading="lazy"
                    className="size-full object-cover"
                  />
                </button>
                {used.has(one.id) && (
                  <span className="pointer-events-none absolute inset-x-0 bottom-0 rounded-b-lg bg-white/90 py-0.5 text-center text-xs font-bold">
                    In the reel
                  </span>
                )}
              </li>
            ))}
          </ul>
          <button className="btn self-start" onClick={() => setSwapping(false)}>
            Back
          </button>
        </>
      ) : (
        <div className="grid gap-5 md:grid-cols-[auto_minmax(0,1fr)]">
          <div className="mx-auto aspect-[9/16] h-[38dvh] overflow-hidden rounded-xl bg-deep md:h-[60dvh]">
            {file.seconds === null ? (
              // eslint-disable-next-line @next/next/no-img-element -- As above.
              <img
                src={picture(file.id, "large")}
                alt={file.name}
                className="size-full object-cover"
              />
            ) : (
              <Loop
                key={file.id}
                id={file.id}
                name={file.name}
                from={shot.src_in}
                to={shot.src_out}
              />
            )}
          </div>
          <div className="flex min-w-0 flex-col gap-5">
            {room > 0.05 && (
              <div className="flex flex-col gap-2">
                <label htmlFor="moment" className="font-bold">
                  Which moment
                </label>
                <input
                  id="moment"
                  type="range"
                  min={0}
                  max={room}
                  step={1 / 30}
                  value={shot.src_in}
                  aria-valuetext={`From ${inSeconds(shot.src_in)}`}
                  className="moment"
                  style={
                    {
                      "--part": `${Math.max(8, (100 * length) / file.seconds!)}%`,
                    } as CSSProperties
                  }
                  onChange={(event) =>
                    onChange({
                      op: "replace_slot",
                      slot: shot.id,
                      media_id: file.id,
                      src_in: Number(event.target.value),
                    })
                  }
                />
                <p className="text-sm text-soft">
                  Slide the frame along your video. It shows{" "}
                  {inSeconds(shot.src_in)} to {inSeconds(shot.src_out)} of{" "}
                  {inSeconds(file.seconds!)}.
                </p>
              </div>
            )}
            <div className="flex flex-col gap-2">
              <p className="font-bold">How long</p>
              <div className="flex items-center gap-3">
                <button
                  className="btn"
                  disabled={!shorter}
                  onClick={() => onChange(shorter!.op)}
                >
                  Shorter
                </button>
                <p
                  role="status"
                  className="min-w-14 text-center text-lg font-bold"
                >
                  {inSeconds(length)}
                </p>
                <button
                  className="btn"
                  disabled={!longer}
                  onClick={() => onChange(longer!.op)}
                >
                  Longer
                </button>
              </div>
              <p className="text-sm text-soft">
                {!longer && !shorter
                  ? "This can't change here. A photo can be 2 seconds at most, and the shot next to this one can't fill the gap."
                  : !longer
                    ? "This is as long as it can be here."
                    : lost
                      ? `Longer takes the place of ${lost === 1 ? "the next shot" : `the next ${lost} shots`}.`
                      : "It changes to the beat. The shot next to it makes room."}
              </p>
            </div>
            <div className="flex flex-col gap-2">
              <p className="font-bold">Place in the reel</p>
              <div className="flex flex-wrap gap-2">
                {(
                  [
                    ["First", 0],
                    ["Earlier", number - 2],
                    ["Later", number],
                    ["Last", shots.length - 1],
                  ] as const
                ).map(([name, position]) => {
                  const op =
                    position >= 0 && position < shots.length
                      ? moved(position)
                      : null;
                  return (
                    <button
                      key={name}
                      className="chip disabled:opacity-40 disabled:hover:border-line"
                      disabled={!op}
                      onClick={() => onChange(op!)}
                    >
                      {name}
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="mt-auto flex flex-wrap gap-3">
              <button
                className="btn"
                disabled={!others.length}
                onClick={() => setSwapping(true)}
              >
                Swap
              </button>
              <button className="btn" onClick={onLeaveOut}>
                {file.leftOut ? "Use in the reel" : "Leave out"}
              </button>
              <button className="btn-main" onClick={onClose}>
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/** Plays a part of a video again and again, cropped as in the reel. */
function Loop({
  id,
  name,
  from,
  to,
}: {
  id: string;
  name: string;
  from: number;
  to: number;
}) {
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const player = video.current!;
    player.currentTime = from;
    let next = requestAnimationFrame(function check() {
      const { currentTime, seeking } = player;
      if (!seeking && (currentTime >= to || currentTime < from - 0.1))
        player.currentTime = from;
      if (player.ended) player.play().catch(() => {});
      next = requestAnimationFrame(check);
    });
    return () => cancelAnimationFrame(next);
  }, [from, to]);
  return (
    <video
      ref={video}
      src={picture(id, "large")}
      poster={picture(id, "small")}
      aria-label={name}
      autoPlay
      muted
      playsInline
      className="size-full object-cover"
    />
  );
}
