"use client";

import {
  type ReactNode,
  useEffect,
  useRef,
  useState,
  useTransition,
} from "react";
import { makeReel } from "@/app/projects/actions";
import { MediaGrid } from "@/components/media-grid";
import { useSteps } from "@/components/steps";
import type { Picture } from "@/lib/files";
import { CHECK, CUTS, FILES, REEL, SONG } from "@/lib/steps";
import { isShort, type Reel, reelProblem, reelUrl } from "@/lib/reels";
import { clock, type Song } from "@/lib/songs";

/** Asks for the reel, and then shows the step with its progress. */
function useMake(projectId: string) {
  const { go } = useSteps();
  const [failed, setFailed] = useState(false);
  const [asking, startAsking] = useTransition();
  const ask = () =>
    startAsking(async () => {
      // A refusal needs no words here: the page then shows what is missing.
      const sent = await makeReel(projectId).then(
        () => true,
        () => false,
      );
      setFailed(!sent);
      if (sent) go(CHECK);
    });
  return { ask, asking, failed };
}

/** Shows all choices once more. Only here the user starts making the reel. */
export function CheckAndMake({
  projectId,
  status,
  error,
  progress,
  notReady,
  note,
  pictures,
  song,
  hasReel,
}: {
  projectId: string;
  status: string;
  error: string | null;
  progress: number;
  /** What is still missing, as a code for reelProblem. */
  notReady: string | null;
  note: string | null;
  /** Those that the reel may use. */
  pictures: Picture[];
  song: Song | null;
  hasReel: boolean;
}) {
  const { saving } = useSteps();
  const { ask, asking, failed } = useMake(projectId);
  const part = song?.status === "analyzed" && song.start !== null;

  return (
    <div className="flex flex-col gap-6">
      <h2>
        {status === "exporting"
          ? "Your reel is on its way"
          : hasReel
            ? "Make another reel?"
            : "Ready to make your reel?"}
      </h2>
      <div className="grid gap-4 md:grid-cols-3">
        <Choice
          name="Photos and videos"
          value={String(pictures.length)}
          step={FILES}
        >
          <div className="grid grid-cols-4 gap-1">
            {pictures.slice(0, 4).map(({ id }) => (
              // eslint-disable-next-line @next/next/no-img-element -- It is small already, and private.
              <img
                key={id}
                src={`/api/media/${id}/small`}
                alt=""
                className="aspect-square rounded-md object-cover"
              />
            ))}
          </div>
        </Choice>
        <Choice
          name="Song"
          value={part ? clock(song.start!) : "None yet"}
          step={SONG}
        >
          {part && (
            <p className="break-words">
              <b>{song.title}</b>, up to {clock(song.end!)}
            </p>
          )}
        </Choice>
        <Choice
          name="Cuts"
          value={song?.cuts ? String(song.cuts.length) : "Automatic"}
          step={CUTS}
        >
          <p>
            {song?.cuts
              ? "Tapped by you. We fill in the gaps."
              : "They follow the song."}
          </p>
        </Choice>
      </div>
      <div className="mx-auto flex w-full max-w-xl flex-col items-center gap-3 text-center">
        {status === "exporting" ? (
          <>
            <p role="status" className="text-lg font-bold">
              Making your reel… {progress}%
            </p>
            <div
              role="progressbar"
              aria-label="Progress of your reel"
              aria-valuenow={progress}
              className="h-3.5 w-full overflow-hidden rounded-full bg-tint"
            >
              <div
                className="h-full rounded-full bg-main transition-[width] duration-700"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p>This takes a few minutes. You can leave this page.</p>
          </>
        ) : (
          <>
            {(failed || status === "failed") && (
              <p role="alert">{reelProblem(failed ? null : error)}</p>
            )}
            <button
              className="btn-main min-h-16 px-12 text-xl"
              disabled={asking || saving || !!notReady}
              onClick={ask}
            >
              {hasReel ? "Make a new reel" : "Make my reel"}
            </button>
            <p>
              {notReady
                ? reelProblem(notReady)
                : (note ?? "Nothing starts until you press this.")}
            </p>
          </>
        )}
      </div>
    </div>
  );
}

function Choice({
  name,
  value,
  step,
  children,
}: {
  name: string;
  value: string;
  step: number;
  children: ReactNode;
}) {
  const { go } = useSteps();
  return (
    <div className="card flex flex-col items-start gap-2">
      <h3 className="text-soft">{name}</h3>
      <p className="text-4xl font-extrabold">{value}</p>
      {children}
      <button
        className="link mt-auto min-h-11"
        aria-label={`Change: ${name}`}
        onClick={() => go(step)}
      >
        Change
      </button>
    </div>
  );
}

/** Plays the reel, and lets the user take pictures out of it. */
export function FinishedReel({
  projectId,
  reel,
  pictures,
  making,
}: {
  projectId: string;
  reel: Reel;
  /** Those in the reel, in order. */
  pictures: Picture[];
  making: boolean;
}) {
  const { saving } = useSteps();
  const { ask, asking, failed } = useMake(projectId);
  const { version, duration, start, song } = reel;
  const gone = pictures.filter((one) => one.leftOut).length;

  return (
    <div className="grid items-start gap-8 md:grid-cols-[minmax(0,20rem)_minmax(0,1fr)]">
      <Player key={version} version={version} />
      <div className="flex flex-col gap-5">
        <h2>Your reel</h2>
        <div className="flex flex-wrap gap-3">
          <a className="btn-main" href={`${reelUrl(version, "no_audio")}?save`}>
            Save video without the song
          </a>
          <a className="btn" href={`${reelUrl(version, "with_audio")}?save`}>
            Save video with the song
          </a>
        </div>
        {isShort(reel) && (
          <p>
            Your reel is {clock(duration)} long, because there wasn&apos;t
            enough to fill a minute. Add more photos or videos for a longer one.
          </p>
        )}
        <details className="card">
          <summary className="font-bold">
            To post it on Instagram or YouTube
          </summary>
          <ol className="mt-3 list-decimal space-y-1 pl-5">
            <li>Post the video without the song.</li>
            <li className="break-words">
              In their app, add {song ? <b>{song}</b> : "your song"} and set it
              to start at <b>{clock(Math.round(start))}</b>.
            </li>
            <li>
              Play it once to check. Their version of the song may start at
              another time.
            </li>
          </ol>
        </details>
        <div>
          <h3 className="text-xl font-bold">In this reel</h3>
          <p className="text-soft">
            Don&apos;t like one? Untick it, and make the reel again. The others
            stay.
          </p>
        </div>
        {failed && <p role="alert">{reelProblem(null)}</p>}
        {gone > 0 && !making && (
          <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-deep p-3 pl-5 text-white">
            <p role="status">
              {gone === 1 ? "1 file" : `${gone} files`} left out
            </p>
            <button
              className="btn-main"
              disabled={asking || saving}
              onClick={ask}
            >
              Make the reel again
            </button>
          </div>
        )}
        <MediaGrid pictures={pictures} />
      </div>
    </div>
  );
}

function Player({ version }: { version: string }) {
  const { step } = useSteps();
  const video = useRef<HTMLVideoElement>(null);
  const tries = useRef(0);
  useEffect(() => {
    if (step !== REEL) video.current?.pause();
  }, [step]);

  /** The browser may keep using a link that has expired. Carries on with a fresh one. */
  function renew() {
    if (++tries.current > 3) return;
    const player = video.current!;
    const { currentTime, paused } = player;
    player.src = `${reelUrl(version, "with_audio")}?again=${Date.now()}`;
    player.currentTime = currentTime;
    if (!paused) player.play().catch(() => {});
  }

  return (
    <video
      ref={video}
      onError={renew}
      onTimeUpdate={() => (tries.current = 0)}
      className="mx-auto aspect-[9/16] max-h-[72dvh] rounded-2xl bg-deep md:sticky md:top-0"
      src={reelUrl(version, "with_audio")}
      aria-label="Your reel"
      controls
      playsInline
      preload="metadata"
    />
  );
}
