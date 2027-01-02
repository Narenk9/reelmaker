"use client";

import { type FormEvent, type ReactNode, useState } from "react";
import { finishSong, startSong } from "@/app/projects/actions";
import { useRefresh } from "@/components/auto-refresh";
import { Icon } from "@/components/icon";
import { useUpload } from "@/components/steps";
import { useLeaveWarning } from "@/components/use-leave-warning";
import { type Song, songProblem, songState } from "@/lib/songs";

const MAX_TRIES = 10; // For one step. With growing pauses this is over 3 minutes.
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** Repeats a step while it throws, such as when the connection drops. */
async function persist<T>(step: () => Promise<T>): Promise<T> {
  for (let tries = 1; ; tries++) {
    // Time without a connection, or with the phone locked, doesn't use up tries.
    while (!navigator.onLine || document.hidden) await sleep(1000);
    try {
      return await step();
    } catch (error) {
      if (tries === MAX_TRIES) throw error;
      await sleep(5000 * Math.min(tries, 6));
    }
  }
}

/** Sends the song to private storage. Returns the code of a problem, if any. */
async function send(project: string, form: FormData): Promise<string | null> {
  const file = form.get("file") as File;
  try {
    const place = await persist(async () => {
      const answer = await startSong(project, {
        title: String(form.get("title")),
        rights: form.has("rights"),
        filename: file.name,
        bytes: file.size,
      });
      if ("problem" in answer) return answer;
      const stored = await fetch(answer.url, { method: "PUT", body: file });
      if (!stored.ok) throw new Error(`Upload refused: ${stored.status}`);
      return answer;
    });
    if ("problem" in place) return place.problem;
    // On its own, so that a lost answer doesn't send the file again.
    const arrived = await persist(() => finishSong(project, place.key));
    return arrived ? null : "failed";
  } catch {
    return "failed";
  }
}

/** Adds the user's own song, which the reel is cut to. */
export function SongUpload({
  projectId,
  song,
  children,
}: {
  projectId: string;
  song: Song | null;
  /** For a song that is ready. */
  children?: ReactNode;
}) {
  const refresh = useRefresh();
  const [sending, setSending] = useState(false);
  useUpload(sending);
  useLeaveWarning(
    sending ? "Your song is still uploading. Leave anyway?" : null,
  );
  const [problem, setProblem] = useState<string | null>(null);
  const [replacing, setReplacing] = useState(false);
  const working = song?.status === "uploaded";
  const usable = working || song?.status === "analyzed";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setProblem(null);
    const found = await send(projectId, form);
    setSending(false);
    setProblem(found);
    if (!found) setReplacing(false);
    void refresh();
  }

  return (
    <div className="flex flex-col gap-5">
      <h2>Song</h2>
      {song && !sending && !problem && (
        <div className="card flex flex-wrap items-center gap-4">
          <span className="rounded-full bg-deep p-4 text-white">
            <Icon name="song" className="size-7" />
          </span>
          <p role="status" className="min-w-0 flex-1 basis-52 break-words">
            <b className="block text-lg">{song.title}</b>
            {songState(song)}
          </p>
          {usable && !replacing && (
            <button className="btn" onClick={() => setReplacing(true)}>
              Choose another song
            </button>
          )}
        </div>
      )}
      {usable && !replacing ? (
        children
      ) : (
        <form
          onSubmit={submit}
          className="mx-auto flex w-full max-w-lg flex-col gap-4"
        >
          <label className="flex flex-col gap-1 font-semibold">
            Song title
            <input className="field" name="title" maxLength={100} required />
          </label>
          <label className="flex flex-col gap-1 font-semibold">
            Song file
            <input
              className="field"
              name="file"
              type="file"
              accept="audio/*,.mp3,.m4a,.wav,.flac,.ogg,.aac"
              required
            />
          </label>
          <label className="flex items-start gap-3">
            <input
              className="mt-1 size-5 shrink-0 accent-main"
              type="checkbox"
              name="rights"
              required
            />
            <span>
              I have the right to use this song file. Reelmaker uses it only to
              make this reel.
            </span>
          </label>
          <p>
            Instagram or YouTube may mute or block a video with a well-known
            song in it. Post the version without sound, then add the song in
            their app.
          </p>
          {problem && <p role="alert">{songProblem(problem)}</p>}
          <button disabled={sending} className="btn-main">
            {sending ? "Uploading…" : "Add song"}
          </button>
          {replacing && !sending && (
            <button
              type="button"
              className="btn"
              onClick={() => {
                setReplacing(false);
                setProblem(null);
              }}
            >
              Keep this song
            </button>
          )}
        </form>
      )}
    </div>
  );
}
