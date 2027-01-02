"use client";

import { useRef, useState, useTransition } from "react";
import { makeReel } from "@/app/projects/actions";
import { isShort, type Reel, reelProblem, reelUrl } from "@/lib/reels";
import { clock } from "@/lib/songs";

/** Makes the reel, shows how far it is, and then plays it. */
export function ReelMaker({
  projectId,
  status,
  error,
  progress,
  notReady,
  note,
  reel,
}: {
  projectId: string;
  status: string;
  error: string | null;
  progress: number;
  /** What is still missing, as a code for reelProblem. */
  notReady: string | null;
  note: string | null;
  reel: Reel | null;
}) {
  const [failed, setFailed] = useState(false);
  const [asking, startAsking] = useTransition();
  const making = status === "exporting";

  const ask = () =>
    startAsking(async () => {
      // A refusal needs no words here: the page then shows what is missing.
      setFailed(
        await makeReel(projectId).then(
          () => false,
          () => true,
        ),
      );
    });

  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold">Your reel</h2>
      {making ? (
        <div className="flex flex-col gap-2">
          <p role="status">Making your reel… {progress}%</p>
          <progress
            className="h-3 w-full accent-black"
            aria-label="Progress of your reel"
            max={100}
            value={progress}
          />
          <p>This takes a few minutes. You can leave this page.</p>
        </div>
      ) : (
        <>
          {(failed || status === "failed") && (
            <p role="alert">{reelProblem(failed ? null : error)}</p>
          )}
          {notReady ? (
            <p>{reelProblem(notReady)}</p>
          ) : (
            <>
              {note && <p>{note}</p>}
              <button
                className={`w-full rounded-lg border border-black p-3 font-medium disabled:opacity-50 ${reel ? "" : "bg-black text-white"}`}
                disabled={asking}
                onClick={ask}
              >
                {reel ? "Make a new reel" : "Make my reel"}
              </button>
            </>
          )}
        </>
      )}
      {reel && <FinishedReel key={reel.version} reel={reel} />}
    </section>
  );
}

function FinishedReel({ reel }: { reel: Reel }) {
  const { version, duration, start, song } = reel;
  const video = useRef<HTMLVideoElement>(null);
  const tries = useRef(0);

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
    <div className="flex flex-col gap-4">
      <video
        ref={video}
        onError={renew}
        onTimeUpdate={() => (tries.current = 0)}
        className="mx-auto aspect-[9/16] max-h-[70dvh] rounded-lg bg-black"
        src={reelUrl(version, "with_audio")}
        aria-label="Your reel"
        controls
        playsInline
        preload="metadata"
      />
      {isShort(reel) && (
        <p>
          Your reel is {clock(duration)} long, because there wasn&apos;t enough
          to fill a minute. Add more photos or videos for a longer one.
        </p>
      )}
      <a
        className="rounded-lg bg-black p-3 text-center font-medium text-white"
        href={`${reelUrl(version, "no_audio")}?save`}
      >
        Save video without the song
      </a>
      <div className="rounded-lg bg-neutral-100 p-4 text-black">
        <p className="font-medium">To post it on Instagram or YouTube</p>
        <ol className="mt-2 list-decimal pl-5">
          <li>Post the video without the song.</li>
          <li className="break-words">
            In their app, add {song ? <b>{song}</b> : "your song"} and set it to
            start at <b>{clock(Math.round(start))}</b>.
          </li>
          <li>
            Play it once to check. Their version of the song may start at
            another time.
          </li>
        </ol>
      </div>
      <a
        className="rounded-lg border p-3 text-center font-medium"
        href={`${reelUrl(version, "with_audio")}?save`}
      >
        Save video with the song
      </a>
    </div>
  );
}
