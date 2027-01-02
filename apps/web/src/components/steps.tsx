"use client";

import Link from "next/link";
import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Icon } from "@/components/icon";
import { listed } from "@/lib/reels";
import { CHECK, CUTS, FILES, REEL, STEPS } from "@/lib/steps";

/** Saves a choice now. Returns whether that worked. */
type Keep = () => Promise<boolean>;

type Shared = {
  step: number;
  go: (step: number) => void;
  /** Whether a choice is still being saved. A reel made now could miss it. */
  saving: boolean;
  /** Whether the last choice couldn't be saved. */
  unsaved: boolean;
  /** Whether there are changes to shots that aren't in a reel yet. */
  unmade: boolean;
  setUnmade: (unmade: boolean) => void;
  /**
   * Counts as saving until the promise ends. Every choice goes through this. `what` names it: a
   * failure is forgotten only when the same choice is saved later.
   */
  save: <T>(what: string, work: Promise<T>) => Promise<T>;
  /** For useDraft() and useUpload(). Each returns how to take it back. */
  addDraft: (step: number, keep: Keep) => () => void;
  addUpload: () => () => void;
};
const Steps = createContext<Shared | null>(null);
export function useSteps(): Shared {
  const shared = useContext(Steps);
  if (!shared) throw new Error("Only inside StepByStep");
  return shared;
}

/** While `waits` is true, a choice in this step isn't saved yet, and Save calls `keep`. */
export function useDraft(step: number, waits: boolean, keep: Keep) {
  const { addDraft } = useSteps();
  const latest = useRef(keep);
  useEffect(() => {
    latest.current = keep;
  });
  useEffect(
    () => (waits ? addDraft(step, () => latest.current()) : undefined),
    [addDraft, step, waits],
  );
}

/** While `busy` is true, the user is told to keep the page open. */
export function useUpload(busy: boolean) {
  const { addUpload } = useSteps();
  useEffect(() => (busy ? addUpload() : undefined), [addUpload, busy]);
}

/**
 * The project as steps that slide sideways. All of them stay loaded, so that uploads go on
 * while the user is at another step.
 */
export function StepByStep({
  title,
  first,
  hasReel,
  status,
  notes,
  changes,
  children,
}: {
  title: string;
  /** Where the user starts. */
  first: number;
  hasReel: boolean;
  /** Of the project. */
  status: string;
  /** A short summary under each step. */
  notes: string[];
  /** What was chosen since the reel was made, in words. */
  changes: string[];
  children: ReactNode[];
}) {
  const [step, setStep] = useState(first);
  const [lastStatus, setLastStatus] = useState(status);
  if (status !== lastStatus) {
    setLastStatus(status);
    // A new reel is shown to people who wait for it. Others aren't interrupted.
    if (status === "done" && step === CHECK) setStep(REEL);
  }
  const last = hasReel ? REEL : CHECK;
  const go = useCallback(
    (to: number) => setStep(Math.min(Math.max(to, FILES), last)),
    [last],
  );
  const [unmade, setUnmade] = useState(false);
  const [saves, setSaves] = useState(0);
  const [failures, setFailures] = useState<ReadonlySet<string>>(new Set());
  const failed = useRef<ReadonlySet<string>>(failures);
  const running = useRef(new Set<Promise<unknown>>());
  const note = useCallback((what: string, bad: boolean) => {
    if (failed.current.has(what) === bad) return;
    const next = new Set(failed.current);
    if (bad) next.add(what);
    else next.delete(what);
    failed.current = next;
    setFailures(next);
  }, []);
  const save = useCallback(
    async <T,>(what: string, work: Promise<T>) => {
      setSaves((n) => n + 1);
      running.current.add(work);
      try {
        const answer = await work;
        // Without an answer it was only a pause before the real request.
        if (answer !== undefined)
          note(what, !answer || ["changed", "failed"].includes(String(answer)));
        return answer;
      } catch (error) {
        note(what, true);
        throw error;
      } finally {
        running.current.delete(work);
        setSaves((n) => n - 1);
      }
    },
    [note],
  );
  const [drafts, setDrafts] = useState<ReadonlyMap<number, Keep>>(new Map());
  const addDraft = useCallback((at: number, keep: Keep) => {
    setDrafts((all) => new Map(all).set(at, keep));
    return () =>
      setDrafts((all) => new Map([...all].filter(([, one]) => one !== keep)));
  }, []);
  const [uploads, setUploads] = useState(0);
  const addUpload = useCallback(() => {
    setUploads((n) => n + 1);
    return () => setUploads((n) => n - 1);
  }, []);
  const [waiting, setWaiting] = useState(false);
  const shownStep = useRef(step);
  useEffect(() => {
    shownStep.current = step;
  }, [step]);

  /** Goes on once everything is stored. After a failure it stays, so that the user sees it. */
  async function saveAndGoOn() {
    setWaiting(true);
    // The user has seen the earlier failures. Those choices are back to what they were.
    for (const what of failed.current) note(what, false);
    const kept = (await drafts.get(step)?.()) ?? true;
    while (running.current.size) await Promise.allSettled([...running.current]);
    setWaiting(false);
    // The user may have gone to another step in the meantime.
    if (kept && !failed.current.size && shownStep.current === step)
      go(step + 1);
  }
  const unsaved = failures.size > 0;
  const shared = useMemo(
    () => ({
      step,
      go,
      saving: saves > 0,
      unsaved,
      save,
      addDraft,
      addUpload,
      unmade,
      setUnmade,
    }),
    [step, go, saves, unsaved, save, addDraft, addUpload, unmade],
  );

  // Starts each step at its top, and tells screen readers about it.
  const slides = useRef<(HTMLElement | null)[]>([]);
  const moved = useRef(false);
  useEffect(() => {
    if (moved.current) slides.current[step]?.focus({ preventScroll: true });
    moved.current = true;
  }, [step]);

  return (
    <Steps value={shared}>
      <div className="flex h-dvh flex-col overflow-hidden">
        <header className="flex flex-wrap items-center gap-x-6 gap-y-1 bg-deep px-4 py-2 text-white md:px-8">
          <Link href="/projects" className="text-sm font-semibold underline">
            Your reels
          </Link>
          <h1 className="min-w-0 flex-1 truncate text-lg tracking-normal md:max-w-60">
            {title}
          </h1>
          <nav
            aria-label="Steps"
            className="flex w-full justify-between gap-1 md:w-auto md:flex-1 md:justify-evenly"
          >
            {STEPS.map((name, n) => (
              <button
                key={name}
                aria-current={n === step ? "step" : undefined}
                aria-label={name}
                disabled={n > last}
                onClick={() => go(n)}
                className="flex min-h-11 items-center gap-2 rounded-full px-2 font-semibold whitespace-nowrap text-white/80 transition-colors hover:text-white disabled:opacity-40 aria-[current]:bg-main aria-[current]:px-3 aria-[current]:text-white lg:px-3"
              >
                <span
                  className={`grid size-6 shrink-0 place-items-center rounded-full border-2 text-xs font-bold ${n < step ? "border-white bg-white text-deep" : "border-current"}`}
                >
                  {n < step ? (
                    <Icon name="check" className="size-3.5" />
                  ) : (
                    n + 1
                  )}
                </span>
                <span className={n === step ? "" : "hidden lg:inline"}>
                  {name}
                </span>
              </button>
            ))}
          </nav>
        </header>
        <main className="relative min-h-0 flex-1 overflow-clip">
          <div
            className="flex h-full transition-transform duration-500 ease-out motion-reduce:transition-none"
            style={{ transform: `translateX(-${step * 100}%)` }}
          >
            {children.map((slide, n) => (
              <section
                key={n}
                ref={(element) => {
                  slides.current[n] = element;
                }}
                aria-label={STEPS[n]}
                tabIndex={-1}
                inert={n !== step}
                className="h-full w-full shrink-0 overflow-x-hidden overflow-y-auto px-4 py-6 outline-none md:px-24"
              >
                <div className="mx-auto max-w-7xl md:h-full">{slide}</div>
              </section>
            ))}
          </div>
          {/* A wide screen has room for arrows at the sides. A phone has the buttons below. */}
          <Arrow
            name="Back"
            className="left-5"
            disabled={step === FILES}
            onClick={() => go(step - 1)}
          />
          <Arrow
            name="Next"
            className="right-5"
            disabled={step >= last}
            onClick={() => go(step + 1)}
          />
        </main>
        <footer
          className={`flex items-center justify-between gap-4 border-t border-line px-4 py-3 md:justify-end md:px-8 ${step > CUTS ? "md:hidden" : ""}`}
        >
          <button
            className="btn md:hidden"
            disabled={step === FILES}
            onClick={() => go(step - 1)}
          >
            Back
          </button>
          <div className="text-center text-sm text-soft md:text-right md:text-base">
            <p className="md:hidden">{notes[step]}</p>
            {step <= CUTS && (
              <p role="status">
                {uploads > 0 ? (
                  "Uploading. Please keep this page open."
                ) : saves > 0 ? (
                  "Saving…"
                ) : unsaved ? (
                  "Your last change couldn't be saved. Please try again."
                ) : drafts.has(step) ? (
                  "Not saved yet."
                ) : changes.length ? (
                  <>
                    Saved. Not in your reel yet
                    {/* A phone has no room for the list. The Check step has it. */}
                    <span className="hidden md:inline">
                      : {listed(changes)}
                    </span>
                    .
                  </>
                ) : (
                  "Everything is saved."
                )}
              </p>
            )}
          </div>
          {step <= CUTS ? (
            <button
              className="btn-main shrink-0"
              disabled={waiting}
              onClick={saveAndGoOn}
            >
              Save<span className="hidden sm:inline">&nbsp;and go on</span>
            </button>
          ) : (
            <button
              className="btn"
              disabled={step >= last}
              onClick={() => go(step + 1)}
            >
              Next
            </button>
          )}
        </footer>
      </div>
    </Steps>
  );
}

function Arrow({
  name,
  className,
  disabled,
  onClick,
}: {
  name: "Back" | "Next";
  className: string;
  disabled: boolean;
  onClick: () => void;
}) {
  return (
    <button
      aria-label={name}
      title={name}
      disabled={disabled}
      onClick={onClick}
      className={`absolute top-1/2 hidden size-14 -translate-y-1/2 place-items-center rounded-full shadow-lg transition-colors disabled:invisible md:grid ${className} ${name === "Next" ? "bg-main text-white hover:bg-main-dark" : "border-2 border-line bg-white hover:border-main"}`}
    >
      <Icon name={name === "Next" ? "next" : "back"} className="size-7" />
    </button>
  );
}
