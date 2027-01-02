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
import { CHECK, FILES, REEL, STEPS } from "@/lib/steps";

type Shared = {
  step: number;
  go: (step: number) => void;
  /** Whether a choice is still being saved. A reel made now could miss it. */
  saving: boolean;
  /** Whether there are changes to shots that aren't in a reel yet. */
  unmade: boolean;
  setUnmade: (unmade: boolean) => void;
  /** Counts as saving until the promise ends. */
  save: <T>(work: Promise<T>) => Promise<T>;
};
const Steps = createContext<Shared | null>(null);
export function useSteps(): Shared {
  const shared = useContext(Steps);
  if (!shared) throw new Error("Only inside StepByStep");
  return shared;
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
  const save = useCallback(async <T,>(work: Promise<T>) => {
    setSaves((n) => n + 1);
    try {
      return await work;
    } finally {
      setSaves((n) => n - 1);
    }
  }, []);
  const shared = useMemo(
    () => ({ step, go, saving: saves > 0, save, unmade, setUnmade }),
    [step, go, saves, save, unmade],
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
        <footer className="flex items-center justify-between gap-4 border-t border-line px-4 py-3 md:hidden">
          <button
            className="btn"
            disabled={step === FILES}
            onClick={() => go(step - 1)}
          >
            Back
          </button>
          <p className="text-center text-sm text-soft">{notes[step]}</p>
          <button
            className={step < CHECK ? "btn-main" : "btn"}
            disabled={step >= last}
            onClick={() => go(step + 1)}
          >
            Next
          </button>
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
