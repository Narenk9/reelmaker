// The refusals from make_reel(), and why the worker could not make one.
const PROBLEMS: Record<string, string> = {
  still_importing:
    "Your files are still coming from Google Drive. You can make your reel after that.",
  still_preparing:
    "Your files are still being prepared. You can make your reel after that.",
  add_song: "Add a song first.",
  no_song: "Your song isn't ready yet.",
  no_media: "Add some photos or videos first.",
  all_left_out: "You left out every photo and video. Tick at least one.",
  reel_changed: "Your reel changed in the meantime. Please try again.",
  song_changed:
    "You chose another song since. Make a new reel in the Check step first.",
  bad_edit: "We couldn't make one of your changes. Your reel is as it was.",
  too_little_media:
    "There wasn't enough for a reel last time. Add a few more photos or videos, then try again.",
};
export const reelProblem = (code: string | null) =>
  PROBLEMS[code ?? ""] ??
  "We couldn't make your reel. Please try again, or try another song.";

export const VARIANTS = ["no_audio", "with_audio"] as const;
export type Variant = (typeof VARIANTS)[number];

/** A finished reel. */
export type Reel = {
  version: string;
  duration: number;
  /** How long its part of the song is. */
  part: number;
  /** Where its part of the song starts, in seconds. */
  start: number;
  /** Null if the project has another song by now. */
  song: string | null;
};

/** Always works: the address gives out a fresh link each time. */
export const reelUrl = (version: string, variant: Variant) =>
  `/api/reels/${version}/${variant}`;

/** Which files the next reel leaves out, or null if it uses them all. */
export function leftOut(statuses: string[]): string | null {
  const waiting = statuses.filter((status) => status === "pending").length;
  const bad = statuses.filter((s) => s === "skipped" || s === "failed").length;
  const files = (n: number) => (n === 1 ? "1 file" : `${n} files`);
  const parts = [
    waiting && `${files(waiting)} not uploaded yet`,
    bad && `${files(bad)} that can't be used`,
  ].filter(Boolean);
  return parts.length
    ? `Your reel will leave out ${parts.join(" and ")}.`
    : null;
}

/** ADR-0029: a full reel ends on a downbeat, so up to a bar or so before its part of the song. */
/** Where a cut may be in a reel, in seconds in its song. */
export type ReelHits = { hits: number[]; downbeats: number[] };

export const isShort = ({ duration, part }: Reel) => part - duration > 5;

/** A name that every phone and computer can store. */
export function fileName(title: string, variant: Variant): string {
  const clean = title.replace(/[\p{C}\s\\/:*?"<>|]+/gu, " ").trim() || "Reel";
  return `${clean} (${variant === "no_audio" ? "no song" : "with song"}).mp4`;
}
