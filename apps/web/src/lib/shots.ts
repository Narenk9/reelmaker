import type { EditOps, Slot } from "@reelmaker/schemas";
import type { Picture } from "./files";

/** One shot of a reel. Its times are seconds, in the reel and in its file. */
export type Shot = Slot & {
  /** Where its video should start, if a move into a longer place shows it from earlier. */
  wanted?: number;
};

export const isSame = (a: Shot, b?: Shot) =>
  a.id === b?.id &&
  a.media_id === b.media_id &&
  a.start === b.start &&
  a.end === b.end &&
  a.src_in === b.src_in;
export type EditOp = EditOps[number];

// The same rules as services/worker/reelmaker_worker/engine/edit.py, which makes the real
// reel. Both are tested with services/worker/tests/golden/edit.json.
const FPS = 30;
const MIN_FRAMES = 10;
const MAX_PHOTO_FRAMES = 61;
const MAX_REEL_FRAMES = 60 * FPS;
const frame = (seconds: number) => Math.floor(seconds * FPS + 0.5);
const round = (seconds: number) => Math.round(seconds * 1e6) / 1e6;

/** The seconds of each video, and null for a photo. */
export type Lengths = Map<string, number | null>;
export const lengthsOf = (pictures: Picture[]): Lengths =>
  new Map(pictures.map(({ id, seconds }) => [id, seconds]));

/** The frames in the reel where a hit of the song allows a cut, and whether it's a downbeat. */
export type Hits = Map<number, boolean>;
export function hitFrames(
  hits: number[],
  start: number,
  downbeats: number[] = [],
): Hits {
  const strong = new Set(downbeats);
  const frames: Hits = new Map();
  for (const hit of hits) {
    const at = frame(hit - start);
    frames.set(at, strong.has(hit) || !!frames.get(at));
  }
  return frames;
}

/** The shots after a change, or null if it doesn't fit. */
export function applyOp(
  shots: Shot[],
  op: EditOp,
  lengths: Lengths,
  hits: Hits,
): Shot[] | null {
  if (op.op === "insert_slot") {
    const after = insert(shots, op, lengths, hits);
    return after && check(after);
  }
  const at = shots.findIndex(({ id }) => id === op.slot);
  const shot = shots[at];
  if (!shot) return null;
  const before = shots.slice(0, at);
  if (op.op === "replace_slot") {
    const [start, end] = [frame(shot.start), frame(shot.end)];
    const now = show(shot, start, end, op.media_id, op.src_in, lengths);
    return now && check([...before, now, ...shots.slice(at + 1)]);
  }

  if (op.op === "move_slot") {
    const after = move(shots, at, op.before, lengths, hits);
    return after && check(after);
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
  if (!next) return check([...before, now]);
  const late = (cut - frame(next.start)) / FPS;
  const srcIn = next.src_out ? Math.max(0, next.src_in + late) : 0;
  const end = frame(next.end);
  const later = show(next, cut, end, next.media_id, srcIn, lengths);
  return later && check([...before, now, later, ...rest.slice(1)]);
}

/** The same photo twice in a row would look like a reel that stands still. */
const check = (shots: Shot[]) =>
  shots.some(
    (shot, n) => !shot.src_out && shot.media_id === shots[n - 1]?.media_id,
  )
    ? null
    : shots;

const longestPhoto = (shot: Shot) =>
  shot.src_out
    ? MAX_PHOTO_FRAMES
    : Math.max(MAX_PHOTO_FRAMES, frame(shot.end) - frame(shot.start));

function move(
  shots: Shot[],
  at: number,
  before: string | null,
  lengths: Lengths,
  hits: Hits,
): Shot[] | null {
  const others = shots.filter((_, n) => n !== at);
  const to = positionOf(others, before);
  if (to < 0 || to === at) return null;
  const order = [...others.slice(0, to), shots[at]!, ...others.slice(to)];
  return rearrange(shots, order, at, to, lengths, hits);
}

/** Shows `order` in the places of `shots`. They differ only between `at` and `to`. */
function rearrange(
  shots: Shot[],
  order: Shot[],
  at: number,
  to: number,
  lengths: Lengths,
  hits: Hits,
): Shot[] | null {
  const [first, last] = [Math.min(at, to), Math.max(at, to) + 1];
  const places = shots.slice(first, last);
  return arrange(
    shots.slice(0, first),
    order.slice(first, last),
    shots.slice(last),
    [frame(places[0]!.start), ...places.map(({ end }) => frame(end))],
    lengths,
    hits,
  );
}

function insert(
  shots: Shot[],
  op: EditOp & { op: "insert_slot" },
  lengths: Lengths,
  hits: Hits,
): Shot[] | null {
  if (shots.some(({ id }) => id === op.slot)) return null;
  const shotAt = ({ start, end }: Shot): Shot => ({
    id: op.slot,
    media_id: op.media_id,
    start,
    end: Math.min(end, start + MAX_PHOTO_FRAMES / FPS),
    src_in: 0,
    src_out: 0,
    wanted: op.src_in,
  });

  if (typeof op.out === "string") {
    const at = positionOf(shots, op.out);
    const others = shots.filter((_, n) => n !== at);
    const to = op.before === op.out ? at : positionOf(others, op.before);
    if (at < 0 || to < 0) return null;
    const now = shotAt(shots[to]!);
    const order = [...others.slice(0, to), now, ...others.slice(to)];
    return rearrange(shots, order, at, to, lengths, hits);
  }

  const to = positionOf(shots, op.before);
  if (to < 0) return null;
  const place = shots[Math.min(to, shots.length - 1)]!;
  const order = [shotAt(place), ...shots.slice(to)];
  const cuts = shots.slice(to).map((one) => frame(one.start));
  cuts.push(frame(shots.at(-1)!.end));
  for (const end of endsAfter(shots, hits)) {
    const all = [...cuts, end];
    const now = arrange(shots.slice(0, to), order, [], all, lengths, hits);
    if (now) return now;
  }
  return null;
}

/**
 * Where the reel could end with one more shot, best first: the latest downbeat, or else the
 * latest hit, but only if another file can still bring it to a downbeat. Some songs have none.
 */
function endsAfter(shots: Shot[], hits: Hits): number[] {
  const reelEnd = frame(shots.at(-1)!.end);
  const longest = Math.min(reelEnd + MAX_PHOTO_FRAMES, MAX_REEL_FRAMES);
  const endings = [...hits].flatMap(([at, strong]) => (strong ? [at] : []));
  const last = Math.max(0, ...endings.filter((at) => at <= MAX_REEL_FRAMES));
  return [...hits]
    .filter(([at]) => at >= reelEnd + MIN_FRAMES && at <= longest)
    .filter(
      ([at, strong]) => !endings.length || strong || at + MIN_FRAMES <= last,
    )
    .sort(([a, x], [b, y]) => Number(y) - Number(x) || b - a)
    .map(([at]) => at);
}

/** Whether another file needs the place of a shot, because the reel can't get longer. */
export const isFull = (shots: Shot[], hits: Hits) =>
  !endsAfter(shots, hits).length;

/** -1 if there is no such shot. */
const positionOf = (shots: Shot[], before: string | null) =>
  before === null ? shots.length : shots.findIndex(({ id }) => id === before);

/**
 * Shows `order` between `cuts`. These stay where they are, so that the reel keeps its rhythm,
 * and only the pictures move. If one wouldn't fit or would repeat a part of its video, or a
 * place is longer than usual because the user made it so, each shot takes its length along,
 * and the cuts go to the nearest hits.
 */
function arrange(
  before: Shot[],
  order: Shot[],
  after: Shot[],
  cuts: number[],
  lengths: Lengths,
  hits: Hits,
): Shot[] | null {
  const fill = (at: number[]) => {
    const shown = order.map((shot, n) => {
      const wanted = shot.wanted ?? shot.src_in;
      const [from, to] = [at[n]!, at[n + 1]!];
      const now = show(shot, from, to, shot.media_id, wanted, lengths);
      return now && { ...now, wanted };
    });
    return shown.every((shot) => shot !== null)
      ? [...before, ...shown, ...after]
      : null;
  };

  const usual = cuts.every(
    (cut, n) => !n || cut - cuts[n - 1]! <= MAX_PHOTO_FRAMES,
  );
  const same = usual && fill(cuts);
  if (same && !same.some((shot, n) => n && repeats(same[n - 1]!, shot)))
    return same;
  const points = [...new Set([...hits.keys(), ...cuts])].sort((a, b) => a - b);
  const moved = [cuts[0]!];
  let target = cuts[0]!;
  for (const [n, shot] of order.slice(0, -1).entries()) {
    target += frame(shot.end) - frame(shot.start);
    const from = moved.at(-1)!;
    const later = order.slice(n + 1); // They must still fill the rest.
    const most = later.reduce((sum, one) => sum + longest(one, lengths), 0);
    const earliest = Math.max(from + MIN_FRAMES, cuts.at(-1)! - most);
    const latest = Math.min(
      from + longest(shot, lengths),
      cuts.at(-1)! - MIN_FRAMES * later.length,
    );
    const near = points.filter((at) => at >= earliest && at <= latest);
    if (!near.length) return null;
    moved.push(
      near.reduce((best, point) =>
        Math.abs(point - target) < Math.abs(best - target) ? point : best,
      ),
    );
  }
  return fill([...moved, cuts.at(-1)!]);
}

/** Whether the same part of a video is in both. */
const repeats = (a: Shot, b: Shot) =>
  a.media_id === b.media_id &&
  a.src_in < b.src_out - 1e-4 &&
  b.src_in < a.src_out - 1e-4;

/** How many frames a shot could show of its own file. */
function longest(shot: Shot, lengths: Lengths): number {
  const length = lengths.get(shot.media_id) ?? null;
  return length === null
    ? longestPhoto(shot)
    : Math.floor((length + 1e-4) * FPS);
}

/** Moves a shot to a position in the list, from 0. */
export const moveTo = (
  shots: Shot[],
  id: string,
  position: number,
): EditOp => ({
  op: "move_slot",
  slot: id,
  before: shots.filter((shot) => shot.id !== id)[position]?.id ?? null,
});

/** Puts a file at a position in the list, from 0. `id` is a new one for its shot. In a full
 * reel the shot `out` makes room. */
export function insertAt(
  shots: Shot[],
  id: string,
  file: Picture,
  position: number,
  out?: string,
): EditOp {
  const before = shots[position]?.id ?? null;
  const others = shots.filter((shot) => shot.id !== out);
  // Without the one that goes, it may land one place earlier.
  const gone = shots.findIndex((shot) => shot.id === out);
  const to = gone >= 0 && gone < position ? position - 1 : position;
  const place = shots[Math.min(to, shots.length - 1)]!;
  const { src_in } = swap(others, { ...place, id }, file);
  const op = { op: "insert_slot", slot: id, media_id: file.id } as const;
  return { ...op, src_in, before, ...(out && { out }) };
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
    if (frames > longestPhoto(shot)) return null;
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
  length === null
    ? frame(shot.end) - frame(shot.start) <= longestPhoto(shot)
    : seconds(shot) <= length + 1e-4;

/**
 * Shows a file instead. A video is shown from the middle of its longest part that isn't in the
 * reel yet, as people often start and stop shakily. If the user trimmed it, only that part counts.
 */
export function swap(
  shots: Shot[],
  shot: Shot,
  { id, seconds: length, part }: Picture,
): EditOp & { op: "replace_slot" } {
  const op = { op: "replace_slot", slot: shot.id, media_id: id } as const;
  if (length === null) return { ...op, src_in: 0 };
  const all = part ?? { from: 0, to: length };
  let free = { from: all.from, to: all.from };
  let end = all.from;
  const shown = shots
    .filter((one) => one.media_id === id && one.id !== shot.id)
    .sort((a, b) => a.src_in - b.src_in);
  for (const next of [...shown, { src_in: all.to, src_out: all.to }]) {
    const to = Math.min(next.src_in, all.to);
    if (to - end > free.to - free.from) free = { from: end, to };
    end = Math.max(end, next.src_out);
  }
  if (free.to - free.from < seconds(shot)) free = all;
  const middle = (free.from + free.to - seconds(shot)) / 2;
  return {
    ...op,
    src_in: Math.max(0, Math.min(middle, length - seconds(shot))),
  };
}

/** Which files can be shown in place of a shot's own. Those not in the reel come first. */
export function othersFor(
  shots: Shot[],
  shot: Shot,
  pictures: Picture[],
): Picture[] {
  const at = shots.indexOf(shot);
  const beside = [shots[at - 1]?.media_id, shots[at + 1]?.media_id];
  const used = new Set(shots.map((one) => one.media_id));
  return pictures
    .filter(
      (one) =>
        !one.leftOut &&
        one.id !== shot.media_id &&
        fits(shot, one.seconds) &&
        !(one.seconds === null && beside.includes(one.id)),
    )
    .sort((a, b) => Number(used.has(a.id)) - Number(used.has(b.id)));
}

/**
 * Makes a shot end one hit later or earlier, or null if it can't. The last shot ends with the
 * reel, so that one starts earlier or later instead.
 */
export function stretch(
  shots: Shot[],
  id: string,
  longer: boolean,
  lengths: Lengths,
  hits: Hits,
): { op: EditOp; shots: Shot[] } | null {
  const at = shots.findIndex((shot) => shot.id === id);
  const isLast = at === shots.length - 1;
  const shot = shots[isLast ? at - 1 : at];
  if (!shot) return null;
  const later = longer !== isLast;
  const now = frame(shot.end);
  const cuts = [
    ...new Set([...hits.keys(), ...shots.map(({ end }) => frame(end))]),
  ]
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
 * counts the shots for which there is none. A trimmed video that is too short comes last, and
 * files that the user `took` out of the reel aren't used.
 */
export function fillGaps(
  shots: Shot[],
  pictures: Picture[],
  took: ReadonlySet<string> = new Set(),
): { ops: EditOp[]; missing: number } {
  const used = new Set(shots.map((shot) => shot.media_id));
  const ops: EditOp[] = [];
  let missing = 0;
  // The longest first, because the fewest files fit there.
  const gaps = [...shots].sort((a, b) => seconds(b) - seconds(a));
  for (const shot of gaps) {
    const at = pictures.findIndex(({ id }) => id === shot.media_id);
    if (!pictures[at]?.leftOut) continue;
    const far = (n: number) => {
      const { part } = pictures[n]!;
      const tooShort = part && !fits(shot, part.to - part.from);
      return Math.abs(n - at) + (tooShort ? pictures.length : 0);
    };
    let best: number | null = null;
    pictures.forEach((one, n) => {
      if (one.leftOut || used.has(one.id) || took.has(one.id)) return;
      if (!fits(shot, one.seconds)) return;
      if (best === null || far(n) < far(best)) best = n;
    });
    if (best === null) missing++;
    else {
      used.add(pictures[best]!.id);
      ops.push(swap(shots, shot, pictures[best]!));
    }
  }
  return { ops, missing };
}

/**
 * What to store for a change that was made to `shots`, which are `unfilled` with `fills`: the
 * change, after the fills it builds on. Those become the user's own choice.
 */
export function withFills(
  shots: Shot[],
  unfilled: Shot[],
  op: EditOp,
  fills: EditOp[],
  lengths: Lengths,
  hits: Hits,
): EditOp[] {
  if (op.op === "replace_slot") return [op];
  // Then those files can still be taken back to where they were.
  const keepsFiles = op.op === "move_slot" || op.op === "insert_slot";
  let without = keepsFiles ? applyOp(unfilled, op, lengths, hits) : null;
  // A file that filled a gap may not fit where its shot is now.
  for (const fill of fills) {
    if (without?.some(({ id }) => id === fill.slot))
      without = applyOp(without, fill, lengths, hits);
  }
  if (without) return [op];
  const after = applyOp(shots, op, lengths, hits) ?? shots;
  const same = new Set(after.filter((shot) => shots.includes(shot)));
  const untouched = new Set([...same].map(({ id }) => id));
  return [...fills.filter(({ slot }) => !untouched.has(slot)), op];
}
