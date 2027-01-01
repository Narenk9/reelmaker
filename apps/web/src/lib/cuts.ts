/** A strong sound or beat: its time in the song, and its strength. Above 1 is strong. */
export type Hit = [time: number, strength: number];

/** The chosen part of the song. All times are seconds in the song. */
export type SongHits = {
  key: string;
  title: string;
  start: number;
  end: number;
  hits: Hit[];
  /** The cuts the user tapped before. */
  cuts: number[] | null;
};

/** The shortest time between cuts. It keeps a reel to 180 cuts a minute. */
const MIN_GAP = 0.34;
const REACH = 0.12; // How far a cut may move to land on a hit.
const USUAL_DELAY = 0.2; // Measured on 70 taps with a laptop's speakers.

/** The hit closest to a time, or null if none is in reach. */
function closest(hits: Hit[], time: number): Hit | null {
  let best: Hit | null = null;
  for (const hit of hits)
    if (Math.abs(hit[0] - time) <= Math.abs((best ?? [time + REACH])[0] - time))
      best = hit;
  return best;
}

/** How well the taps land on strong hits if they all came `delay` seconds late. */
function fit(taps: number[], hits: Hit[], delay: number): number {
  let total = 0;
  for (const tap of taps) {
    const hit = closest(hits, tap - delay);
    if (!hit) continue;
    const near = 1 - Math.abs(hit[0] - tap + delay) / REACH;
    total += near * Math.min(3, Math.max(0, hit[1] + 1));
  }
  return total / taps.length - Math.abs(delay - USUAL_DELAY) / 2;
}

/**
 * People tap a little after the sound, and wireless headphones add to that. This finds
 * the delay that all taps share, takes it off, and moves each cut to the hit it was for.
 */
export function cutsFromTaps(
  taps: number[],
  { hits, start, end }: Pick<SongHits, "hits" | "start" | "end">,
): number[] {
  if (!taps.length) return [];
  let delay = USUAL_DELAY;
  // A few taps say too little about the delay.
  if (taps.length >= 8) {
    for (let other = 0; other <= 0.6; other += 0.01)
      if (fit(taps, hits, other) > fit(taps, hits, delay)) delay = other;
  }
  const cuts: number[] = [];
  for (const tap of [...taps].sort((a, b) => a - b)) {
    // A hit that is already taken, or too close to the last cut, leaves the tap where it was.
    const options = [closest(hits, tap - delay)?.[0], tap - delay];
    const time = options.find(
      (at) =>
        at !== undefined &&
        at - (cuts.at(-1) ?? start) >= MIN_GAP &&
        end - at >= MIN_GAP,
    );
    if (time !== undefined) cuts.push(Math.round(time * 1000) / 1000);
  }
  return cuts;
}
