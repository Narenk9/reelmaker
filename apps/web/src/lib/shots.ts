import type { EditOps, Slot } from "@reelmaker/schemas";
import type { Picture } from "./files";

/** One shot of a reel. Its times are seconds, in the reel and in its file. */
export type Shot = Slot;
export type EditOp = EditOps[number];

// The same rules as services/worker/reelmaker_worker/engine/edit.py, which makes the real
// reel. Both are tested with services/worker/tests/golden/edit.json.
const FPS = 30;
const MIN_FRAMES = 10;
const MAX_PHOTO_FRAMES = 61;
const frame = (seconds: number) => Math.floor(seconds * FPS + 0.5);
const round = (seconds: number) => Math.round(seconds * 1e6) / 1e6;

/** The seconds of each video, and null for a photo. */
export type Lengths = Map<string, number | null>;
export const lengthsOf = (pictures: Picture[]): Lengths =>
  new Map(pictures.map(({ id, seconds }) => [id, seconds]));

/** The frames in the reel where a hit of the song allows a cut. */
export const hitFrames = (hits: number[], start: number) =>
  new Set(hits.map((hit) => frame(hit - start)));

/** The shots after a change, or null if it doesn't fit. */
export function applyOp(
  shots: Shot[],
  op: EditOp,
  lengths: Lengths,
  hits: Set<number>,
): Shot[] | null {
  const at = shots.findIndex(({ id }) => id === op.slot);
  const shot = shots[at];
  if (!shot) return null;
  const before = shots.slice(0, at);
  if (op.op === "replace_slot") {
    const [start, end] = [frame(shot.start), frame(shot.end)];
    const now = show(shot, start, end, op.media_id, op.src_in, lengths);
    return now && [...before, now, ...shots.slice(at + 1)];
  }

  const cut = frame(op.end);
  const reelEnd = frame(shots.at(-1)!.end);
  const allowed = hits.has(cut) || shots.some(({ end }) => frame(end) === cut);
  if (!allowed || cut > reelEnd) return null;
  const rest = shots.slice(at + 1).filter(({ end }) => frame(end) > cut);
  if (!rest.length && cut !== reelEnd) return null;
  const start = frame(shot.start);
  const now = show(shot, start, cut, shot.media_id, shot.src_in, lengths);
  if (!now) return null;
  const next = rest[0];
  if (!next) return [...before, now];
  const late = (cut - frame(next.start)) / FPS;
  const srcIn = next.src_out ? Math.max(0, next.src_in + late) : 0;
  const end = frame(next.end);
  const later = show(next, cut, end, next.media_id, srcIn, lengths);
  return later && [...before, now, later, ...rest.slice(1)];
}

function show(
  shot: Shot,
  start: number,
  end: number,
  media_id: string,
  src_in: number,
  lengths: Lengths,
): Shot | null {
  const frames = end - start;
  const seconds = frames / FPS;
  const length = lengths.get(media_id);
  if (length === undefined || frames < MIN_FRAMES) return null;
  const times = { start: round(start / FPS), end: round(end / FPS) };
  if (length === null) {
    const longest = Math.max(
      MAX_PHOTO_FRAMES,
      frame(shot.end) - frame(shot.start),
    );
    if (frames > longest) return null;
    return { id: shot.id, media_id, ...times, src_in: 0, src_out: 0 };
  }
  if (seconds > length + 1e-4) return null;
  const from = Math.max(0, Math.min(src_in, length - seconds));
  return {
    id: shot.id,
    media_id,
    ...times,
    src_in: round(from),
    src_out: round(from + seconds),
  };
}

export const seconds = ({ start, end }: Shot) => end - start;
export const fits = (shot: Shot, length: number | null) =>
  length === null || seconds(shot) <= length + 1e-4;

/** Shows a file instead: a video from its middle, as people often start and stop shakily. */
export const swap = (shot: Shot, { id, seconds: length }: Picture): EditOp => ({
  op: "replace_slot",
  slot: shot.id,
  media_id: id,
  src_in: length === null ? 0 : Math.max(0, (length - seconds(shot)) / 2),
});

/**
 * Makes a shot end one hit later or earlier, or null if it can't. The last shot ends with the
 * reel, so that one starts earlier or later instead.
 */
export function stretch(
  shots: Shot[],
  id: string,
  longer: boolean,
  lengths: Lengths,
  hits: Set<number>,
): { op: EditOp; shots: Shot[] } | null {
  const at = shots.findIndex((shot) => shot.id === id);
  const isLast = at === shots.length - 1;
  const shot = shots[isLast ? at - 1 : at];
  if (!shot) return null;
  const later = longer !== isLast;
  const now = frame(shot.end);
  const cuts = [...new Set([...hits, ...shots.map(({ end }) => frame(end))])]
    .filter((cut) => (later ? cut > now : cut < now))
    .sort((a, b) => (later ? a - b : b - a));
  for (const cut of cuts) {
    const op: EditOp = {
      op: "resize_slot",
      slot: shot.id,
      end: round(cut / FPS),
    };
    const after = applyOp(shots, op, lengths, hits);
    if (after?.some((one) => one.id === id)) return { op, shots: after };
  }
  return null;
}

/**
 * For each shot of a file that is left out: the unused file taken closest to it. `missing`
 * counts the shots for which there is none.
 */
export function fillGaps(
  shots: Shot[],
  pictures: Picture[],
): { ops: EditOp[]; missing: number } {
  const used = new Set(shots.map((shot) => shot.media_id));
  const ops: EditOp[] = [];
  let missing = 0;
  for (const shot of shots) {
    const at = pictures.findIndex(({ id }) => id === shot.media_id);
    if (!pictures[at]?.leftOut) continue;
    let best: number | null = null;
    pictures.forEach((one, n) => {
      if (one.leftOut || used.has(one.id) || !fits(shot, one.seconds)) return;
      if (best === null || Math.abs(n - at) < Math.abs(best - at)) best = n;
    });
    if (best === null) missing++;
    else {
      used.add(pictures[best]!.id);
      ops.push(swap(shot, pictures[best]!));
    }
  }
  return { ops, missing };
}
