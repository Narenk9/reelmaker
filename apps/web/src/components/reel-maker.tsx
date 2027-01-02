"use client";

import {
  type ReactNode,
  useEffect,
  useRef,
  useState,
  useTransition,
} from "react";
import { makeReel } from "@/app/projects/actions";
import { ShotEditor } from "@/components/shot-editor";
import { useSteps } from "@/components/steps";
import type { Picture } from "@/lib/files";
import type { Shot } from "@/lib/shots";
import { CHECK, CUTS, FILES, REEL, SONG } from "@/lib/steps";
import {
  isShort,
  listed,
  type Reel,
  type ReelHits,
  reelProblem,
  reelUrl,
} from "@/lib/reels";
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
  canEdit,
  edited,
  changes,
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
  /** Not if the song was replaced since. */
  canEdit: boolean;
  /** Whether the user changed single shots of the reel. */
  edited: boolean;
  /** What was chosen since the reel was made, in words. New files aside. */
  changes: string[];
}) {
  const { go, saving, unsaved, unmade } = useSteps();
  const { ask, asking, failed } = useMake(projectId);
  const part = song?.status === "analyzed" && song.start !== null;
  const late = canEdit ? pictures.filter((one) => one.isNew).length : 0;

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
            {unsaved && (
              <p role="alert">
                Your last change wasn&apos;t saved. Please go back and make it
                again.
              </p>
            )}
            {changes.length > 0 && (
              <p className="card w-full">
                <b>Your reel doesn&apos;t show this yet:</b> {listed(changes)}.
                Make a new reel to see it.
              </p>
            )}
            {late > 0 && (
              <div className="card flex w-full flex-col items-center gap-3">
                <p>
                  <b>
                    You added {late} {late === 1 ? "file" : "files"} since your
                    reel.
                  </b>{" "}
                  Put them where you want in <b>Your reel</b>. Your changes
                  stay.
                </p>
                <button
                  className={
                    changes.length ? "btn" : "btn-main min-h-16 px-12 text-xl"
                  }
                  onClick={() => go(REEL)}
                >
                  Go to your reel
                </button>
              </div>
            )}
            <button
              className={
                late && !changes.length
                  ? "btn"
                  : "btn-main min-h-16 px-12 text-xl"
              }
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
            {(edited || unmade) && (
              <p>
                A new reel starts over, without your changes to single shots. To
                keep those, go on in <b>Your reel</b>.
              </p>
            )}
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

/** Plays the reel, and lets the user change single shots. */
export function FinishedReel({
  projectId,
  reel,
  slots,
  hits,
  pictures,
  making,
  changes,
}: {
  projectId: string;
  reel: Reel;
  slots: Shot[];
  /** Where a cut may be, in seconds in the song. Null if the song was replaced since. */
  hits: ReelHits | null;
  /** All of the project, in the order they were taken. */
  pictures: Picture[];
  making: boolean;
  /** As in the Check step. */
  changes: string[];
}) {
  const { go, unmade } = useSteps();
  const { version, duration, start, song } = reel;

  return (
    <div className="grid grid-cols-1 items-start gap-8 md:grid-cols-[minmax(0,20rem)_minmax(0,1fr)]">
      <Player key={version} version={version} />
      <div className="flex flex-col gap-5">
        <h2>Your reel</h2>
        {/* With changes to single shots, the user is offered to make only those. */}
        {changes.length > 0 && !making && !unmade && (
          <div className="card flex flex-wrap items-center gap-x-6 gap-y-3">
            <p className="min-w-0 flex-1 basis-64">
              <b>Your reel doesn&apos;t show this yet:</b> {listed(changes)}.
            </p>
            <button className="btn-main" onClick={() => go(CHECK)}>
              Update my reel
            </button>
          </div>
        )}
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
            enough to fill a minute. Put in more photos or videos below for a
            longer one.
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
        {hits ? (
          <ShotEditor
            key={version}
            projectId={projectId}
            version={version}
            start={start}
            slots={slots}
            hits={hits}
            pictures={pictures}
            making={making}
          />
        ) : (
          <p className="card">{reelProblem("song_changed")}</p>
        )}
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
