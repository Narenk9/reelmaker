import { NOT_UPLOADED, UPLOADED, WAITING } from "./uploads";

/** A file in the project's list, with its state in words. */
export type Row = { id: string; name: string; state: string };

/** In seconds. */
export type Part = { from: number; to: number };

/** At each time in a video, how far the frame is from the left or the top, in percent. */
export type Aim = { side: "left" | "top"; at: [number, number][] };

/** Around the faces, as place_crop() in the worker does. */
export function aimAt(
  focus: [number, number][] | null,
  width: number | null,
  height: number | null,
): Aim | undefined {
  if (!focus?.length || !width || !height) return;
  const ratio = width / height / (9 / 16);
  const shown = Math.min(ratio, 1 / ratio);
  if (shown > 0.99) return;
  return {
    side: ratio > 1 ? "left" : "top",
    at: focus.map(([time, centre]) => [
      time,
      Math.round(((centre - shown / 2) / (1 - shown)) * 100),
    ]),
  };
}

/** For `object-position`. Of a video, in the part that a shot shows. */
export function aimed(
  aim: Aim | undefined,
  from = 0,
  to = 0,
): string | undefined {
  const near = aim?.at.filter(
    ([time]) => to <= from || (time >= from - 0.25 && time <= to + 0.25),
  );
  if (!near?.length) return;
  const mean = Math.round(
    near.reduce((sum, [, percent]) => sum + percent, 0) / near.length,
  );
  return aim!.side === "left" ? `${mean}% 50%` : `50% ${mean}%`;
}

/** A photo or video that is ready. */
export type Picture = {
  id: string;
  name: string;
  /** How long a video is. Null for a photo. */
  seconds: number | null;
  leftOut: boolean;
  /** The part of a video that the user chose. */
  part?: Part | null;
  /** Where the reel looks at it. Without it, at the middle. */
  aim?: Aim;
  /** Whether it came after the last reel. */
  isNew?: boolean;
};

export const KINDS = ["All", "Videos", "Photos", "Left out"] as const;
export type Kind = (typeof KINDS)[number];

export const ofKind = (pictures: Picture[], kind: Kind) =>
  pictures.filter(
    ({ seconds, leftOut }) =>
      kind === "All" ||
      (kind === "Left out"
        ? leftOut
        : (kind === "Videos") === (seconds !== null)),
  );

/**
 * Which file comes after `id` once it is moved to the place of `over`, or null for the end.
 * `shown` may be only some of `all`, and then the file stays next to what the user sees.
 */
export function movedBefore(
  all: Picture[],
  shown: Picture[],
  id: string,
  over: string,
): string | null {
  const at = (list: Picture[], one: string) =>
    list.findIndex((file) => file.id === one);
  if (at(shown, id) > at(shown, over)) return over;
  const others = all.filter((file) => file.id !== id);
  return others[at(others, over) + 1]?.id ?? null;
}

export function moveFile(
  all: Picture[],
  id: string,
  before: string | null,
): Picture[] {
  const others = all.filter((file) => file.id !== id);
  const at = others.findIndex((file) => file.id === before);
  const file = all.find((one) => one.id === id)!;
  return others.toSpliced(at < 0 ? others.length : at, 0, file);
}

export const MIN_PART = 1; // Seconds.

/** Moves the start or the end of a part, or all of it, to a time in the video. */
export function movePart(
  { from, to }: Part,
  edge: "from" | "to" | "both",
  time: number,
  length: number,
): Part {
  const within = (least: number, most: number) =>
    Math.round(Math.min(Math.max(time, least), most) * 100) / 100;
  if (edge === "from") return { from: within(0, to - MIN_PART), to };
  if (edge === "to") return { from, to: within(from + MIN_PART, length) };
  const start = within(0, length - (to - from));
  return { from: start, to: start + to - from };
}

/** Null for (almost) all of the video. */
export const partOrAll = (part: Part, length: number): Part | null =>
  part.from < 0.05 && part.to > length - 0.05 ? null : part;

// Why the worker could not use a file.
const PROBLEMS: Record<string, string> = {
  duplicate: "Left out. It's the same as another file.",
  not_media: "Can't be used. It isn't a photo or video.",
  unsupported: "Can't be used. This kind of video isn't supported.",
  broken: "Can't be used. The file is damaged.",
  too_big: "Left out. A reel can have up to 4 GB of files.",
  too_slow: "Can't be used. It took too long to prepare.",
};
const PREPARING = "Preparing…";
export const READY = "Ready";
const COPYING = "Copying…";
const NOT_COPIED = "Not copied from Google Photos yet.";

/** What to tell the user about a stored file. */
export function fileState(
  status: string,
  error: string | null,
  source = "device",
): string {
  if (status === "pending" && source === "drive") return COPYING;
  if (status === "pending" && source === "photos") return NOT_COPIED;
  if (status === "pending") return NOT_UPLOADED;
  if (status === "uploaded") return PREPARING;
  if (status === "ingested" || status === "analyzed") return READY;
  return (
    PROBLEMS[error ?? ""] ?? "Can't be used. Something went wrong with it."
  );
}

export const canRemove = ({ state }: Row) =>
  ![UPLOADED, PREPARING, READY, COPYING].includes(state);

const isMoving = (state: string) => state === WAITING || state.endsWith("%");

/** The list from the database, except for the files that this screen is uploading. */
export function mergeRows(shown: Row[], saved: Row[]): Row[] {
  const byId = (rows: Row[]) => new Map(rows.map((row) => [row.id, row]));
  const moving = byId(shown.filter((row) => isMoving(row.state)));
  const here = byId(
    shown.filter((row) => isMoving(row.state) || row.state === UPLOADED),
  );
  const merged = saved.map((row) => {
    // A file may have arrived after the database was asked.
    const mine = row.state === NOT_UPLOADED && here.get(row.id);
    moving.delete(row.id);
    return mine || row;
  });
  return [...merged, ...moving.values()];
}

/** What the user still has to wait for. */
export function waitingFor(rows: Row[]): string | null {
  const count = (states: (state: string) => boolean) =>
    rows.filter((row) => states(row.state)).length;
  const parts = [
    [count(isMoving), "uploading"],
    [count((state) => state === COPYING), "being copied"],
    [
      count((state) => state === PREPARING || state === UPLOADED),
      "being prepared",
    ],
  ]
    .filter(([n]) => n)
    .map(([n, what]) => `${n} ${what}`);
  return parts.length ? `${parts.join(", ")}…` : null;
}
