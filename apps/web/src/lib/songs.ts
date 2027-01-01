// The refusals from start_song() and from the worker's analysis.
const PROBLEMS: Record<string, string> = {
  rights_required: "Please tick the box to continue.",
  bad_title: "Enter the song title, up to 100 characters.",
  empty: "This file is empty.",
  too_big: "This file is too big. Choose one of up to 50 MB.",
  not_audio: "This isn't a song file we can read. Try an MP3 or M4A.",
  too_short: "This song is too short. It needs to be at least 1 minute long.",
  too_long: "This file is too long. Choose a song of up to 15 minutes.",
  no_beat:
    "We couldn't find enough of a beat in this song. Please try another one.",
};
export const songProblem = (code: string) =>
  PROBLEMS[code] ?? "Something went wrong. Please try again.";

export const clock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export type Song = {
  title: string;
  status: string;
  error: string | null;
  start: number | null;
  end: number | null;
  preview: string | null;
  /** The cuts the user tapped. Null means automatic. */
  cuts: number[] | null;
};

/** What to tell the user about their song. */
export function songState({ status, error, start, end }: Song): string {
  if (status === "uploaded") return "Finding the best part…";
  if (status === "analyzed" && start !== null && end !== null)
    return `Ready. Your reel will use ${clock(start)} to ${clock(end)}.`;
  return songProblem(error ?? "");
}

/** What the user can choose from. All times are in seconds. */
export type SongParts = {
  key: string;
  title: string;
  start: number;
  length: number;
  /** Where the part may start, in order. */
  starts: number[];
  /** The loudness of each half second, from 0 to 100. */
  waveform: number[];
  /** Best first. */
  suggested: number[];
};

/** The index of the allowed start closest to a time. */
export function nearest(starts: number[], time: number): number {
  const after = starts.findIndex((start) => start >= time);
  if (after === -1) return starts.length - 1;
  if (after === 0) return 0;
  return time - starts[after - 1]! <= starts[after]! - time ? after - 1 : after;
}

export const cutsState = (cuts: number[] | null) =>
  cuts
    ? `Your reel will use your own cuts (${cuts.length}).`
    : "The cuts follow the song automatically.";
