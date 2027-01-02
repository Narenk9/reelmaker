"use client";

import { type PointerEvent, useEffect, useRef, useState } from "react";
import { picture } from "@/components/media-grid";
import { MIN_PART, movePart, type Part, partOrAll } from "@/lib/files";

type Edge = "from" | "to" | "both";
const inSeconds = (time: number) => `${time.toFixed(1)} s`;
const KEYS: Record<string, number> = {
  ArrowLeft: -0.1,
  ArrowDown: -0.1,
  ArrowRight: 0.1,
  ArrowUp: 0.1,
};

/** Plays a video, and lets the user choose the part of it that the reel may use. */
export function Trimmer({
  id,
  name,
  seconds,
  part,
  onTrim,
}: {
  id: string;
  name: string;
  seconds: number;
  part: Part | null;
  /** When the user lets go. Null is all of the video. */
  onTrim: (part: Part | null) => void;
}) {
  const all = { from: 0, to: seconds };
  const [now, setNow] = useState(part ?? all);
  const [playing, setPlaying] = useState(false);
  const [dragged, setDragged] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  const strip = useRef<HTMLDivElement>(null);
  const line = useRef<HTMLDivElement>(null);
  // What is held, where that began, and how far from the edge.
  const held = useRef<{ edge: Edge; x: number; by: number; moved: boolean }>(
    null,
  );
  // The screen may still show an earlier one when the user lets go.
  const latest = useRef(now);
  const canTrim = seconds > MIN_PART;

  useEffect(() => {
    const player = video.current!;
    let next = requestAnimationFrame(function check() {
      const { currentTime, seeking, paused, ended } = player;
      line.current!.style.left = `${Math.min(100, (100 * currentTime) / seconds)}%`;
      if (!held.current && !seeking && (!paused || ended)) {
        if (ended || currentTime >= now.to || currentTime < now.from - 0.1)
          player.currentTime = now.from;
        if (ended) player.play().catch(() => {});
      }
      next = requestAnimationFrame(check);
    });
    return () => cancelAnimationFrame(next);
  }, [now, seconds]);

  const timeAt = (x: number) => {
    const { left, width } = strip.current!.getBoundingClientRect();
    return ((x - left) / width) * seconds;
  };

  function change(edge: Edge, time: number) {
    const next = movePart(latest.current, edge, time, seconds);
    latest.current = next;
    setNow(next);
    // The picture at the end that moves. The last one is just before the end.
    video.current!.currentTime = edge === "to" ? next.to - 0.05 : next.from;
  }
  const keep = () => onTrim(partOrAll(latest.current, seconds));

  const hold = (edge: Edge) => ({
    onPointerDown: (event: PointerEvent) => {
      if (event.button) return;
      event.currentTarget.setPointerCapture(event.pointerId);
      const start = edge === "to" ? now.to : now.from;
      const by = timeAt(event.clientX) - start;
      held.current = { edge, x: event.clientX, by, moved: false };
    },
    onPointerMove: (event: PointerEvent) => {
      const grip = held.current;
      if (!grip) return;
      if (!grip.moved) {
        if (Math.abs(event.clientX - grip.x) < 3) return; // Still a tap.
        grip.moved = true;
        setDragged(true);
        video.current!.pause();
      }
      change(edge, timeAt(event.clientX) - grip.by);
    },
    onPointerUp: (event: PointerEvent) => {
      const grip = held.current;
      held.current = null;
      setDragged(false);
      if (!grip) return;
      if (!grip.moved) {
        if (edge === "both") video.current!.currentTime = timeAt(event.clientX);
        return;
      }
      keep();
      video.current!.currentTime = latest.current.from;
      video.current!.play().catch(() => {});
    },
    onPointerCancel: () => {
      if (held.current?.moved) keep();
      held.current = null;
      setDragged(false);
    },
  });

  const handle = (edge: "from" | "to", label: string) => (
    <div
      role="slider"
      tabIndex={0}
      aria-label={label}
      aria-valuemin={edge === "from" ? 0 : now.from + MIN_PART}
      aria-valuemax={edge === "from" ? now.to - MIN_PART : seconds}
      aria-valuenow={now[edge]}
      aria-valuetext={inSeconds(now[edge])}
      {...hold(edge)}
      onKeyDown={(event) => {
        const by = KEYS[event.key];
        if (!by) return;
        event.preventDefault();
        event.stopPropagation(); // The arrows also go to the next file.
        change(edge, latest.current[edge] + by);
      }}
      onKeyUp={({ key }) => {
        if (KEYS[key]) keep();
      }}
      className={`absolute inset-y-0 z-10 grid w-6 cursor-ew-resize touch-none place-items-center bg-main before:absolute before:inset-y-0 before:w-10 ${edge === "from" ? "right-full rounded-l-xl before:right-0" : "left-full rounded-r-xl before:left-0"}`}
    >
      <span className="h-5 w-1 rounded-full bg-white" />
    </div>
  );

  return (
    <div className="flex flex-col gap-3">
      <video
        ref={video}
        src={picture(id, "large")}
        poster={picture(id, "small")}
        aria-label={name}
        autoPlay
        playsInline
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onLoadedMetadata={(event) => {
          event.currentTarget.currentTime = now.from;
        }}
        className="h-[34dvh] w-full sm:h-[44dvh] rounded-xl bg-deep object-contain"
      />
      <div className="rounded-xl bg-tint px-6">
        <div ref={strip} className="relative h-12 select-none">
          <div
            ref={line}
            className="pointer-events-none absolute inset-y-0 z-20 w-0.5 bg-ink"
          />
          {canTrim && (
            <div
              className="absolute inset-y-0"
              style={{
                left: `${(100 * now.from) / seconds}%`,
                right: `${100 - (100 * now.to) / seconds}%`,
              }}
            >
              {handle("from", "Start")}
              <div
                {...hold("both")}
                className={`h-full touch-none border-y-4 border-main bg-main/15 ${dragged ? "cursor-grabbing" : "cursor-grab"}`}
              />
              {handle("to", "End")}
            </div>
          )}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <button
          className="btn"
          onClick={() => {
            if (playing) video.current!.pause();
            else video.current!.play().catch(() => {});
          }}
        >
          {playing ? "Pause" : "Play"}
        </button>
        <p className="order-last basis-full text-sm text-soft sm:order-none sm:flex-1 sm:basis-0">
          {!canTrim ? (
            "This video is too short to trim."
          ) : (
            <>
              <b className="text-ink">
                {inSeconds(now.to - now.from)} of {inSeconds(seconds)}.
              </b>{" "}
              Drag the ends to the part you want. One shot shows 2 seconds of it
              at most.
            </>
          )}
        </p>
        {partOrAll(now, seconds) && (
          <button
            className="link"
            onClick={() => {
              latest.current = all;
              setNow(all);
              onTrim(null);
            }}
          >
            Use all of it
          </button>
        )}
      </div>
    </div>
  );
}
