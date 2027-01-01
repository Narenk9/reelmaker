"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { finishSong, startSong } from "@/app/projects/actions";
import { cutsState, type Song, songProblem, songState } from "@/lib/songs";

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
}: {
  projectId: string;
  song: Song | null;
}) {
  const router = useRouter();
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [replacing, setReplacing] = useState(false);
  const working = song?.status === "uploaded";
  const usable = working || song?.status === "analyzed";

  useEffect(() => {
    if (!working) return;
    const timer = setInterval(() => router.refresh(), 3000);
    return () => clearInterval(timer);
  }, [working, router]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setProblem(null);
    const found = await send(projectId, form);
    setSending(false);
    setProblem(found);
    if (!found) setReplacing(false);
    router.refresh();
  }

  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold">Song</h2>
      {song && !sending && !problem && (
        <p role="status" className="break-words">
          <b>{song.title}</b>: {songState(song)}
        </p>
      )}
      {usable && !replacing ? (
        <div className="flex flex-col items-start gap-3">
          {song.preview && (
            <>
              <Link
                href={`/projects/${projectId}/song`}
                className="w-full rounded-lg border p-3 text-center font-medium"
              >
                Choose another part
              </Link>
              <p>{cutsState(song.cuts)}</p>
              <Link
                href={`/projects/${projectId}/cuts`}
                className="w-full rounded-lg border p-3 text-center font-medium"
              >
                {song.cuts ? "Change your cuts" : "Tap your own cuts"}
              </Link>
            </>
          )}
          <button className="underline" onClick={() => setReplacing(true)}>
            Choose another song
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="flex flex-col gap-4">
          <label className="flex flex-col gap-1">
            Song title
            <input
              className="rounded-lg border p-3"
              name="title"
              maxLength={100}
              required
            />
          </label>
          <label className="flex flex-col gap-1">
            Song file
            <input
              className="rounded-lg border p-3"
              name="file"
              type="file"
              accept="audio/*,.mp3,.m4a,.wav,.flac,.ogg,.aac"
              required
            />
          </label>
          <label className="flex items-start gap-3">
            <input
              className="mt-1 size-5 shrink-0"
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
          <button
            disabled={sending}
            className="w-full rounded-lg bg-black p-3 font-medium text-white disabled:opacity-50"
          >
            {sending ? "Uploading…" : "Add song"}
          </button>
        </form>
      )}
    </section>
  );
}
