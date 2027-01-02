"use client";

import { useEffect, useRef, useState } from "react";
import { chooseCuts } from "@/app/projects/actions";
import { useDraft, useSteps } from "@/components/steps";
import { CHECK, CUTS } from "@/lib/steps";
import { useSongLink } from "@/components/use-song-link";
import { cutsFromTaps, type SongHits } from "@/lib/cuts";
import { clock } from "@/lib/songs";

// Stand-ins for photos: equally light, so that quick changes don't flash.
const PICTURES = ["bg-main", "bg-sky-700", "bg-violet-700", "bg-green-800"];
const STEP_BACK = 5; // Seconds.

type Mode = "ready" | "tapping" | "paused" | "done" | "watching";

/** Lets the user tap along with the song, and then watch the cuts they made. */
function CutTapper({
  projectId,
  song,
  url,
  active,
}: {
  projectId: string;
  song: SongHits;
  url: string;
  /** Whether the user wants their own cuts. */
  active: boolean;
}) {
  const { start, end } = song;
  const audio = useRef<HTMLAudioElement>(null);
  const line = useRef<HTMLDivElement>(null);
  const [mode, setMode] = useState<Mode>(song.cuts ? "done" : "ready");
  const [taps, setTaps] = useState<number[]>([]);
  const [cuts, setCuts] = useState<number[]>(song.cuts ?? []);
  const [picture, setPicture] = useState(0);
  const at = useRef(start); // Kept here, because a new link starts from zero.
  const link = useSongLink(audio, song.key, url, interrupt);
  const { step, go, save: hold } = useSteps();
  const isOpen = step === CUTS && active;
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState("");
  const stoppedAt = useRef(-1000);
  const running = mode === "tapping" || mode === "watching";
  const marks = mode === "done" || mode === "watching" ? cuts : taps;

  /** Something other than the user stops the song. The taps so far are kept. */
  function interrupt() {
    stoppedAt.current = performance.now();
    audio.current!.pause();
    setMode((now) =>
      now === "tapping" ? "paused" : now === "watching" ? "done" : now,
    );
  }

  function play(next: Mode, from = at.current) {
    const sound = audio.current!;
    at.current = from;
    sound.currentTime = from;
    setMode(next);
    sound.play().catch((error: Error) => {
      // Pausing straight away also ends up here, and is fine.
      if (error.name !== "AbortError") interrupt();
    });
  }

  function finish() {
    stoppedAt.current = performance.now();
    audio.current!.pause();
    if (mode === "watching") return setMode("done");
    const made = cutsFromTaps(taps, song);
    if (made.length) setCuts(made);
    // Without new cuts, the earlier ones stay.
    setMode(made.length || cuts.length ? "done" : "ready");
  }

  function startOver() {
    if (link.broken) return link.retry();
    setTaps([]);
    setPicture(0);
    play("tapping", start);
  }

  function stepBack() {
    if (link.broken) return link.retry();
    const time = Math.max(start, at.current - STEP_BACK);
    setTaps(taps.filter((tap) => tap < time));
    play("tapping", time);
  }

  function tap() {
    if (mode === "tapping") {
      // The sound may still be loading.
      const time = audio.current!.currentTime;
      if (audio.current!.paused || time <= start) return;
      setTaps((all) => [...all, time]);
      setPicture((n) => n + 1);
      return;
    }
    // A last tap, just after the song has stopped, shouldn't start anything.
    if (performance.now() - stoppedAt.current < 500) return;
    if (link.broken) return link.retry();
    if (mode === "ready") startOver();
    if (mode === "paused") play("tapping");
    if (mode === "done") play("watching", start);
    if (mode === "watching") finish();
  }

  /** Returns whether that worked. */
  async function save(list: number[]): Promise<boolean> {
    setSaving(true);
    setProblem("");
    const answer = await hold(
      "cuts",
      chooseCuts(projectId, song.key, start, list),
    ).catch(() => "failed" as const);
    setSaving(false);
    if (answer === "saved") return true;
    setProblem(
      answer === "changed"
        ? "The song or its part has changed. Please tap again."
        : "We couldn't save your cuts. Please try again.",
    );
    return false;
  }

  // The space bar taps too. While tapping it does nothing else, even on another button.
  const pad = useRef<HTMLButtonElement>(null);
  const pressed = useRef(false); // By a tap that was counted.
  const press = useRef<(focused: Element | null) => boolean>(() => false);
  useEffect(() => {
    press.current = (focused) => {
      if (!isOpen) return false;
      if (mode !== "tapping" && focused !== pad.current) {
        if (focused?.matches("a, button")) return false;
      }
      tap();
      return true;
    };
  });
  useEffect(() => {
    let used = false;
    const onKey = (event: KeyboardEvent) => {
      if (event.code !== "Space") return;
      if (event.repeat || press.current(document.activeElement)) {
        event.preventDefault();
        used = true;
      }
    };
    // Firefox still clicks the focused button when the key is released.
    const onRelease = (event: KeyboardEvent) => {
      if (event.code !== "Space") return;
      if (used) event.preventDefault();
      used = false;
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("keyup", onRelease);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("keyup", onRelease);
    };
  }, []);

  const stop = useRef(finish);
  useEffect(() => {
    stop.current = finish;
  });
  useEffect(() => {
    if (!running) return;
    const sound = audio.current!;
    let frame = 0;
    const follow = () => {
      if (sound.ended) return stop.current();
      // A new link starts from zero, which isn't where the user is.
      if (sound.paused) {
        frame = requestAnimationFrame(follow);
        return;
      }
      const time = Math.max(start, sound.currentTime);
      at.current = time;
      line.current!.style.left = `${((time - start) / (end - start)) * 100}%`;
      if (mode === "watching") setPicture(cuts.filter((t) => t <= time).length);
      if (time >= end) stop.current();
      else frame = requestAnimationFrame(follow);
    };
    frame = requestAnimationFrame(follow);
    return () => cancelAnimationFrame(frame);
  }, [running, mode, cuts, start, end]);

  // Tapping makes no sense while the page is hidden.
  const pauseNow = useRef(interrupt);
  useEffect(() => {
    pauseNow.current = interrupt;
  });
  useEffect(() => {
    const onHide = () => {
      if (document.hidden) pauseNow.current();
    };
    document.addEventListener("visibilitychange", onHide);
    return () => document.removeEventListener("visibilitychange", onHide);
  }, []);

  const made = !active
    ? []
    : mode === "done" || mode === "watching"
      ? cuts
      : cutsFromTaps(taps, song);
  const isNew = made.length > 0 && String(made) !== String(song.cuts);
  useDraft(CUTS, isNew, () => {
    interrupt();
    return save(made);
  });
  // Going to another step keeps the cuts too, also without the button.
  const leave = useRef(() => {});
  useEffect(() => {
    leave.current = () => {
      interrupt();
      if (isNew) void save(made);
    };
  });
  const wasOpen = useRef(isOpen);
  useEffect(() => {
    if (wasOpen.current && !isOpen) leave.current();
    wasOpen.current = isOpen;
  }, [isOpen]);

  const [big, small] = {
    ready: ["Start", "The song starts when you tap here."],
    tapping: ["Tap", "Each time the picture should change"],
    paused: ["Continue", "Carry on from here."],
    done: ["Watch your cuts", "The colours change where your pictures will."],
    watching: ["Stop", ""],
  }[mode];

  return (
    <div className="flex flex-col gap-4">
      <div>
        {/* Gone once the song plays, so that the buttons below fit on a phone. */}
        {mode === "ready" && (
          <p className="text-soft">
            Tap along with the song, or press the space bar. Don&apos;t worry
            about being exact: your cuts move onto the beat or sound you tapped
            to. Gaps of more than 2 seconds are filled in for you.
          </p>
        )}
      </div>
      <audio
        preload="auto"
        {...link.audio}
        onPause={({ currentTarget: { paused, ended } }) => {
          // Such as when headphones disconnect, or a call comes in.
          if (paused && !ended) interrupt();
        }}
      />

      <button
        ref={pad}
        className={`flex h-[36dvh] min-h-44 w-full touch-manipulation flex-col items-center justify-center gap-2 rounded-3xl text-white select-none ${PICTURES[picture % PICTURES.length]}`}
        onPointerDown={(event) => {
          pressed.current = event.button === 0 && mode === "tapping";
          if (pressed.current) tap();
        }}
        onClick={() => {
          // The song may have stopped since the finger came down.
          if (!pressed.current && mode !== "tapping") tap();
          pressed.current = false;
        }}
      >
        <span className="text-4xl font-semibold">{big}</span>
        <span>{small}</span>
      </button>

      <div className="relative h-10 rounded-lg bg-tint">
        {marks.map((time, n) => (
          <div
            key={n}
            className="absolute inset-y-1 w-0.5 rounded bg-main"
            style={{ left: `${((time - start) / (end - start)) * 100}%` }}
          />
        ))}
        <div
          ref={line}
          hidden={!running && mode !== "paused"}
          className="absolute inset-y-0 w-0.5 bg-ink"
        />
      </div>
      <p role="status" className="text-center tabular-nums">
        {marks.length === 1 ? "1 cut" : `${marks.length} cuts`} · {clock(start)}{" "}
        to {clock(end)}
      </p>
      {link.broken && (
        <p role="alert">The song didn&apos;t load. Please try again.</p>
      )}

      {problem && <p role="alert">{problem}</p>}

      {(mode === "tapping" || mode === "paused") && (
        <div className="grid grid-cols-2 gap-3">
          <button className="btn" onClick={stepBack}>
            Redo {STEP_BACK} seconds
          </button>
          {mode === "tapping" ? (
            <button className="btn" onClick={interrupt}>
              Pause
            </button>
          ) : (
            <button className="btn" onClick={startOver}>
              Start over
            </button>
          )}
          <button
            className="btn col-span-2"
            disabled={!taps.length}
            onClick={finish}
          >
            Finish here
          </button>
        </div>
      )}
      {(mode === "done" || mode === "watching") && (
        <div className="grid gap-3 sm:grid-cols-2">
          <button
            className="btn-main"
            disabled={saving}
            onClick={async () => {
              if (await save(cuts)) go(CHECK);
            }}
          >
            Use these cuts
          </button>
          <button className="btn" onClick={startOver}>
            Tap again from the start
          </button>
        </div>
      )}
    </div>
  );
}

/** Offers cuts that follow the song, or the user's own. */
export function CutsChoice({
  projectId,
  song,
  url,
}: {
  projectId: string;
  song: SongHits;
  url: string;
}) {
  const { save } = useSteps();
  const [own, setOwn] = useState(!!song.cuts);
  const [failed, setFailed] = useState(false);

  async function automatic() {
    setFailed(false);
    setOwn(false);
    if (!song.cuts) return;
    const answer = await save(
      "cuts",
      chooseCuts(projectId, song.key, song.start, null),
    ).catch(() => "failed" as const);
    if (answer === "saved") return;
    setOwn(true);
    setFailed(true);
  }

  const option =
    "flex flex-col gap-1 rounded-2xl border-2 border-line p-5 text-left transition-colors hover:border-main aria-pressed:border-main aria-pressed:bg-tint";
  return (
    <div className="flex flex-col gap-5">
      <div className="grid gap-3 sm:grid-cols-2">
        <button aria-pressed={!own} className={option} onClick={automatic}>
          <b className="text-lg">Cut to the beat for me</b>
          <span className="text-soft">
            The cuts follow the song. Good for most reels.
          </span>
        </button>
        <button
          aria-pressed={own}
          className={option}
          onClick={() => setOwn(true)}
        >
          <b className="text-lg">Tap the cuts myself</b>
          <span className="text-soft">
            Listen, and tap when the picture should change.
          </span>
        </button>
      </div>
      {failed && (
        <p role="alert">We couldn&apos;t save that. Please try again.</p>
      )}
      {/* Stays loaded, so that the taps are still there if the user comes back to them. */}
      <div hidden={!own}>
        <CutTapper projectId={projectId} song={song} url={url} active={own} />
      </div>
    </div>
  );
}
