"use client";

import { type PointerEvent, useEffect, useRef, useState } from "react";
import { chooseSection } from "@/app/projects/actions";
import { useDraft, useSteps } from "@/components/steps";
import { SONG } from "@/lib/steps";
import { useSongLink } from "@/components/use-song-link";
import { clock, nearest, type SongParts } from "@/lib/songs";

const FRAME = 0.8; // The width of the frame, as a share of the strip.
const SIDE = `${((1 - FRAME) / 2) * 100}%`;

/** One bar for each half second of the song. */
function Waveform({ levels }: { levels: number[] }) {
  const bars = levels
    .map((level, n) => {
      const height = Math.max(4, level);
      return `M${n + 0.2} ${50 - height / 2}h.6v${height}h-.6z`;
    })
    .join("");
  return (
    <svg
      aria-hidden
      className="h-full w-full fill-main"
      viewBox={`0 0 ${levels.length} 100`}
      preserveAspectRatio="none"
    >
      <path d={bars} />
    </svg>
  );
}

/** Lets the user slide the song under a frame, which shows the part the reel will use. */
export function SongPicker({
  projectId,
  song,
  url,
  hasCuts,
}: {
  projectId: string;
  song: SongParts;
  url: string;
  hasCuts: boolean;
}) {
  const { starts, length, suggested } = song;
  const part = Math.min(60, length); // Seconds that fit in the frame.
  const strip = useRef<HTMLDivElement>(null);
  const audio = useRef<HTMLAudioElement>(null);
  const line = useRef<HTMLDivElement>(null);
  const finish = useRef(() => {});
  const settling = useRef<ReturnType<typeof setTimeout>>(undefined);
  // While the strip moves by itself, its position doesn't change the choice.
  const gliding = useRef(false);
  const target = useRef(0);
  const slid = useRef(0); // When the user last slid the song.
  const [at, setAt] = useState(() => nearest(starts, song.start));
  const [playing, setPlaying] = useState(false);
  const link = useSongLink(audio, song.key, url, () => setPlaying(false));
  const start = starts[at]!;
  const end = Math.min(start + part, length);
  const { step, save } = useSteps();
  const [failed, setFailed] = useState(false);
  // What the last request asked for. The page may still show what was there before.
  const [saved, setSaved] = useState(song.start);
  const isSaved = nearest(starts, saved) === at;

  async function keep(): Promise<boolean> {
    setFailed(false);
    setSaved(start);
    const worked = await save(
      "song",
      chooseSection(projectId, song.key, start),
    ).catch(() => false);
    if (!worked) {
      setFailed(true);
      setSaved(song.start);
    }
    return worked;
  }
  /** Asks first if the user would lose the cuts they tapped. */
  async function keepOrGoBack(): Promise<boolean> {
    const sure =
      !hasCuts ||
      confirm(
        "Use the new part of the song? This removes the cuts you tapped.",
      );
    if (sure) return keep();
    choose(nearest(starts, saved));
    return true;
  }
  useDraft(SONG, !isSaved, keepOrGoBack);
  // A choice is saved by itself, unless it would delete the cuts the user tapped.
  const keepNow = useRef(keep);
  useEffect(() => {
    keepNow.current = keep;
  });
  // Leaving the page doesn't wait for the pause after the last choice.
  const unsaved = useRef<number | null>(null);
  useEffect(
    () => () => {
      if (unsaved.current !== null)
        void chooseSection(projectId, song.key, unsaved.current);
    },
    [projectId, song.key],
  );
  const waits = hasCuts || failed;
  useEffect(() => {
    if (isSaved || waits) return;
    let done = false;
    // The step counts as saving from now on, so that no reel is made with the earlier part.
    void save(
      "song",
      new Promise<void>((resolve) => {
        finish.current = resolve;
      }),
    );
    unsaved.current = start;
    const timer = setTimeout(() => {
      done = true;
      unsaved.current = null;
      void keepNow.current();
      finish.current();
    }, 600);
    return () => {
      clearTimeout(timer);
      unsaved.current = null;
      if (!done) finish.current();
    };
  }, [start, isSaved, waits, save]);

  // The user may go on without deciding about the cuts they tapped.
  const decide = useRef(() => {});
  useEffect(() => {
    decide.current = () => {
      if (!isSaved && hasCuts) void keepOrGoBack();
    };
  });
  useEffect(() => {
    if (step !== SONG) decide.current();
  }, [step]);

  const [lastStep, setLastStep] = useState(step);
  if (step !== lastStep) {
    setLastStep(step);
    if (step !== SONG) setPlaying(false);
  }

  const pixels = () => (strip.current!.clientWidth * FRAME) / part;

  function glide(index: number, behavior: ScrollBehavior = "smooth") {
    if (!strip.current) return; // The page is closing.
    gliding.current = true;
    target.current = starts[index]! * pixels();
    strip.current.scrollTo({ left: target.current, behavior });
    settle();
  }

  function settle() {
    clearTimeout(settling.current);
    settling.current = setTimeout(() => {
      if (!gliding.current) {
        const index = nearest(starts, strip.current!.scrollLeft / pixels());
        setAt(index);
        glide(index);
        return;
      }
      // In case the glide was cut short.
      strip.current!.scrollTo({ left: target.current, behavior: "instant" });
      gliding.current = false;
    }, 150);
  }

  function choose(index: number) {
    setAt(index);
    glide(index);
  }

  function onScroll() {
    if (!gliding.current) {
      slid.current = performance.now();
      setAt(nearest(starts, strip.current!.scrollLeft / pixels()));
    }
    settle();
  }

  // Keeps the chosen part in the frame when the page opens, or the phone is turned.
  const keepInFrame = useRef(() => {});
  useEffect(() => {
    keepInFrame.current = () => glide(at, "instant");
  });
  useEffect(() => {
    const watcher = new ResizeObserver(() => keepInFrame.current());
    watcher.observe(strip.current!);
    return () => {
      watcher.disconnect();
      clearTimeout(settling.current);
    };
  }, []);

  // Plays the chosen part. Another choice while it plays starts that part.
  useEffect(() => {
    const sound = audio.current!;
    if (!playing) return;
    let frame = 0;
    let over = false;
    // Waits until the user stops sliding, so that they don't hear scraps of the song.
    const wait = performance.now() - slid.current < 300 ? 300 : 0;
    const from = setTimeout(() => {
      sound.currentTime = start;
      sound.play().catch(() => {
        if (!over) setPlaying(false);
      });
      const follow = () => {
        const done = (sound.currentTime - start) / (end - start);
        line.current!.style.left = `${Math.min(1, Math.max(0, done)) * 100}%`;
        if (done >= 1 || sound.ended) setPlaying(false);
        else frame = requestAnimationFrame(follow);
      };
      follow();
      // Such as when headphones disconnect, or a call comes in.
      sound.addEventListener("pause", stopped);
    }, wait);
    const stopped = () => setPlaying(false);
    return () => {
      over = true;
      sound.removeEventListener("pause", stopped);
      clearTimeout(from);
      cancelAnimationFrame(frame);
      sound.pause();
    };
  }, [playing, start, end]);

  function drag(event: PointerEvent) {
    gliding.current = false;
    // Touch already scrolls the strip, with its usual feel.
    if (event.pointerType !== "mouse") return;
    event.currentTarget.setPointerCapture(event.pointerId);
  }
  function move(event: PointerEvent) {
    if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
    gliding.current = false;
    strip.current!.scrollLeft -= event.movementX;
  }

  const ideas = [
    ...suggested.map((time, n) => ({
      time,
      label: n ? `Suggestion ${n + 1}` : "Best match",
    })),
    { time: starts[0]!, label: "From the beginning" },
  ];

  return (
    <div className="flex flex-col gap-5">
      <p className="text-soft">
        Slide the song to the part you want. Your reel is cut to this part.
      </p>
      <audio
        preload="auto"
        // The page may be hidden, which stops the moving line but not the sound.
        onTimeUpdate={(event) => {
          const { paused, currentTime } = event.currentTarget;
          if (!paused && currentTime >= end) setPlaying(false);
        }}
        {...link.audio}
      />

      <div className="flex flex-col gap-2">
        <div className="relative h-36 overflow-hidden rounded-2xl bg-tint">
          <div
            ref={strip}
            role="group"
            aria-label="Song. Scroll to move the part."
            tabIndex={0}
            className="h-full cursor-grab touch-pan-x overflow-x-auto overscroll-x-contain select-none [scrollbar-width:none] active:cursor-grabbing"
            onScroll={onScroll}
            onPointerDown={drag}
            onPointerMove={move}
            onTouchMove={() => (gliding.current = false)}
            onWheel={() => (gliding.current = false)}
            onKeyDown={() => (gliding.current = false)}
          >
            <div
              className="h-full py-4"
              style={{
                width: `${(FRAME * (length / part) + 1 - FRAME) * 100}%`,
                paddingInline: SIDE,
              }}
            >
              <Waveform levels={song.waveform} />
            </div>
          </div>
          <div
            className="pointer-events-none absolute inset-y-0 left-0 bg-white/70"
            style={{ width: SIDE }}
          />
          <div
            className="pointer-events-none absolute inset-y-0 right-0 bg-white/70"
            style={{ width: SIDE }}
          />
          <div
            className="pointer-events-none absolute inset-y-0 rounded-xl border-4 border-main"
            style={{ left: SIDE, right: SIDE }}
          >
            <div
              ref={line}
              hidden={!playing}
              className="absolute inset-y-0 w-0.5 bg-ink"
            />
          </div>
        </div>
        <div className="flex items-center justify-between">
          <button
            className="size-12 rounded-full border-2 border-line text-xl transition-colors hover:border-main disabled:opacity-30"
            aria-label="Earlier"
            disabled={at === 0}
            onClick={() => choose(at - 1)}
          >
            ‹
          </button>
          <p role="status" className="text-lg font-medium tabular-nums">
            {clock(start)} to {clock(end)}
          </p>
          <button
            className="size-12 rounded-full border-2 border-line text-xl transition-colors hover:border-main disabled:opacity-30"
            aria-label="Later"
            disabled={at === starts.length - 1}
            onClick={() => choose(at + 1)}
          >
            ›
          </button>
        </div>
      </div>

      <button
        className="btn-main w-full sm:w-auto sm:self-center"
        onClick={() => {
          if (link.broken) link.retry();
          else setPlaying(!playing);
        }}
      >
        {playing ? "Pause" : "Play this part"}
      </button>
      {link.broken && (
        <p role="alert">The song didn&apos;t load. Please try again.</p>
      )}

      <div className="flex flex-wrap justify-center gap-2">
        {ideas.map(({ time, label }) => {
          const index = nearest(starts, time);
          return (
            <button
              key={label}
              aria-pressed={index === at}
              className="chip"
              onClick={() => {
                choose(index);
                setPlaying(true);
              }}
            >
              {label} · {clock(time)}
            </button>
          );
        })}
      </div>

      {!isSaved && hasCuts && (
        <div className="card flex flex-wrap items-center justify-between gap-3">
          <p className="min-w-0 flex-1 basis-60">
            This removes the cuts you tapped, because they belong to the other
            part.
          </p>
          <button className="btn" onClick={keep}>
            Use this part
          </button>
        </div>
      )}
      {failed && (
        <p role="alert">
          We couldn&apos;t save that.{" "}
          <button className="link" onClick={keep}>
            Try again
          </button>
        </p>
      )}
    </div>
  );
}
