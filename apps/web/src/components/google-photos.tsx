"use client";

import { useEffect, useRef, useState } from "react";
import { addPhotos } from "@/app/projects/actions";
import { useRefresh } from "@/components/auto-refresh";
import { refusal } from "@/lib/drive";
import {
  claims,
  hasFailed,
  isReady,
  millis,
  photosProblem,
  type PickedItem,
} from "@/lib/photos";

const API = "https://photospicker.googleapis.com/v1";
const SCOPE =
  "https://www.googleapis.com/auth/photospicker.mediaitems.readonly";
const SCRIPT = "https://accounts.google.com/gsi/client";
const MAX_FILES = 200;
const AT_ONCE = 2;
const MAX_TRIES = 5;
const MAX_CONVERT_MS = 15 * 60_000;
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

type TokenAnswer = { access_token?: string; scope?: string };
type Google = {
  accounts: {
    oauth2: {
      initTokenClient(options: {
        client_id: string;
        scope: string;
        callback: (answer: TokenAnswer) => void;
        error_callback: (error: { type?: string }) => void;
      }): { requestAccessToken(): void };
    };
  };
};
type Session = {
  id: string;
  pickerUri: string;
  mediaItemsSet?: boolean;
  pollingConfig?: { pollInterval?: string; timeoutIn?: string };
};
type Refused = { name: string; problem: string };

/** A problem that photosProblem can explain. */
class Problem extends Error {}

async function google<T>(
  token: string,
  path: string,
  init?: RequestInit,
): Promise<T> {
  for (let tries = 1; ; tries++) {
    const response = await fetch(`${API}/${path}`, {
      ...init,
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => null);
    if (response?.ok) return response.json();
    if (response?.status === 401) throw new Problem("expired");
    if (response && response.status < 500 && response.status !== 429) {
      const body = await response.json().catch(() => null);
      throw new Problem(
        body?.error?.status === "FAILED_PRECONDITION" ? "no_account" : "failed",
      );
    }
    if (tries === MAX_TRIES) throw new Problem("failed");
    await sleep(2000 * tries);
  }
}

async function list(token: string, session: string): Promise<PickedItem[]> {
  const items: PickedItem[] = [];
  let page = "";
  do {
    const query = new URLSearchParams({ sessionId: session, pageSize: "100" });
    if (page) query.set("pageToken", page);
    const answer = await google<{
      mediaItems?: PickedItem[];
      nextPageToken?: string;
    }>(token, `mediaItems?${query}`);
    items.push(...(answer.mediaItems ?? []));
    page = answer.nextPageToken ?? "";
  } while (page);
  return items;
}

/** Waits until the user has chosen. Returns Google's id of the choice, or null if they left. */
async function choose(
  token: string,
  isCurrent: () => boolean,
  open: (uri: string) => void,
): Promise<string | null> {
  let session = await google<Session>(token, "sessions", {
    method: "POST",
    body: JSON.stringify({
      pickingConfig: { maxItemCount: String(MAX_FILES) },
    }),
  });
  const { id, pollingConfig } = session;
  if (!isCurrent()) return null;
  open(`${session.pickerUri}/autoclose`);
  const until = Date.now() + millis(pollingConfig?.timeoutIn, 30 * 60_000);
  while (!session.mediaItemsSet) {
    if (Date.now() > until) throw new Problem("timeout");
    await sleep(millis(pollingConfig?.pollInterval, 5000));
    if (!isCurrent()) return null;
    session = await google<Session>(token, `sessions/${id}`);
  }
  return id;
}

/**
 * Lets the user choose files in Google Photos. Google's token stays in this page, and goes along
 * with each request to copy a file. That is why the page has to stay open.
 */
export function GooglePhotos({
  projectId,
  clientId,
}: {
  projectId: string;
  clientId: string;
}) {
  const refresh = useRefresh();
  const [ready, setReady] = useState(false);
  const [step, setStep] = useState<"start" | "choose" | "copy">("start");
  const [pickerUri, setPickerUri] = useState("");
  const [progress, setProgress] = useState({ done: 0, all: 0 });
  const [problem, setProblem] = useState<string | null>(null);
  const [refused, setRefused] = useState<Refused[]>([]);
  const [copied, setCopied] = useState<number | null>(null);
  const run = useRef(0); // Which attempt is the current one. Leaving the page ends it.

  useEffect(() => () => void run.current++, []);
  useEffect(() => {
    if (step !== "copy") return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    // Links inside the app don't cause that event, but they end the copying too.
    const ask = (event: MouseEvent) => {
      const link = (event.target as Element).closest("a");
      if (!link || link.target || link.pathname.startsWith("/api/")) return;
      if (confirm("Your photos are still being copied. Leave anyway?")) return;
      event.preventDefault();
      event.stopPropagation();
    };
    // A phone whose screen goes off would stop the copying.
    let lock: Promise<WakeLockSentinel | undefined> | undefined;
    const keepScreenOn = () => {
      if (!document.hidden)
        lock = navigator.wakeLock?.request("screen").catch(() => undefined);
    };
    keepScreenOn();
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", ask, true);
    document.addEventListener("visibilitychange", keepScreenOn);
    return () => {
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", ask, true);
      document.removeEventListener("visibilitychange", keepScreenOn);
      void lock?.then((held) => held?.release());
    };
  }, [step]);

  /** Google's script is loaded only for people who want this. */
  function load() {
    if ("google" in window) return setReady(true);
    // It may still be loading from an earlier visit to this page.
    const known = document.querySelector<HTMLScriptElement>(
      `script[src="${SCRIPT}"]`,
    );
    const script = known ?? document.createElement("script");
    script.addEventListener("load", () => setReady(true));
    script.addEventListener("error", () => {
      script.remove();
      setProblem("failed");
    });
    if (known) return;
    script.src = SCRIPT;
    document.head.append(script);
  }

  function signIn() {
    setProblem(null);
    setRefused([]);
    setCopied(null);
    const fail = (code: string) => {
      setStep("start");
      setProblem(code);
    };
    (window as unknown as { google: Google }).google.accounts.oauth2
      .initTokenClient({
        client_id: clientId,
        scope: SCOPE,
        callback({ access_token, scope }) {
          if (!access_token || !scope?.split(" ").includes(SCOPE))
            return fail("denied");
          const mine = ++run.current;
          work(access_token, () => run.current === mine)
            .catch((error: unknown) => {
              if (run.current === mine)
                fail(error instanceof Problem ? error.message : "failed");
            })
            .finally(() => void refresh());
        },
        error_callback: ({ type }) =>
          fail(type === "popup_failed_to_open" ? "blocked" : "closed"),
      })
      .requestAccessToken();
  }

  async function work(token: string, isCurrent: () => boolean) {
    const id = await choose(token, isCurrent, (uri) => {
      setPickerUri(uri);
      setStep("choose");
    });
    if (!id) return;
    const items = await list(token, id);
    if (!items.length) throw new Problem("nothing");
    setStep("copy");
    await copyAll(token, id, items, isCurrent);
    // Only tidying up: the session ends by itself too.
    void fetch(`${API}/sessions/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => {});
    if (isCurrent()) setStep("start");
  }

  async function copyAll(
    token: string,
    session: string,
    items: PickedItem[],
    isCurrent: () => boolean,
  ) {
    const answers = await addPhotos(projectId, items.map(claims));
    void refresh();
    const left: { item: PickedItem; key: string }[] = [];
    const not: Refused[] = [];
    let done = 0;
    answers.forEach((answer, i) => {
      const item = items[i]!;
      if ("problem" in answer)
        not.push({ name: claims(item).name, problem: answer.problem });
      else if ("done" in answer) done++;
      else left.push({ item, key: answer.key });
    });
    const all = done + left.length;
    setRefused([...not]);
    setProgress({ done, all });

    let stopped: unknown;
    const worker = async () => {
      for (let next = left.shift(); next; next = left.shift()) {
        if (!isCurrent() || stopped) return;
        try {
          const found = await copy(token, session, next.item, next.key);
          if (found) not.push({ name: claims(next.item).name, problem: found });
          else done++;
        } catch (error) {
          stopped = error;
          return;
        }
        setRefused([...not]);
        setProgress({ done, all });
        void refresh();
      }
    };
    await Promise.all(Array.from({ length: AT_ONCE }, worker));
    if (stopped) throw stopped;
    setCopied(done);
  }

  const copying = step === "copy";
  return (
    <div className="flex flex-col gap-3">
      {copying ? (
        <p role="status">
          Copying {progress.done} of {progress.all} from Google Photos… Keep
          this page open until it&apos;s done.
        </p>
      ) : (
        <details onToggle={(event) => event.currentTarget.open && load()}>
          <summary className="cursor-pointer underline">
            Choose from Google Photos
          </summary>
          <div className="mt-3 flex flex-col gap-3">
            {step === "start" ? (
              <>
                <p>
                  Google asks you to sign in, and then shows your photos. We
                  only get the ones you choose. Videos come as copies that
                  Google has converted.
                </p>
                <button
                  disabled={!ready}
                  onClick={signIn}
                  className="w-full rounded-lg border border-black p-3 font-medium disabled:opacity-50"
                >
                  Sign in to Google
                </button>
              </>
            ) : (
              <>
                <p>
                  Choose your photos and videos, press Done there, then come
                  back to this page.
                </p>
                <a
                  href={pickerUri}
                  target="_blank"
                  rel="noreferrer"
                  className="w-full rounded-lg border border-black p-3 text-center font-medium"
                >
                  Open Google Photos
                </a>
              </>
            )}
          </div>
        </details>
      )}
      {problem && <p role="alert">{photosProblem(problem)}</p>}
      {copied !== null && (
        <p role="status">
          {copied === 1 ? "1 file is" : `${copied} files are`} copied from
          Google Photos.
        </p>
      )}
      {refused.length > 0 && (
        <ul className="flex flex-col gap-1">
          {refused.map(({ name, problem }, i) => (
            <li key={i} className="break-words">
              <b>{name}</b>: {refusal(problem)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Asks our server to copy one file. Returns why it can't be used, if so. */
async function copy(
  token: string,
  session: string,
  item: PickedItem,
  key: string,
): Promise<string | null> {
  const giveUpAt = Date.now() + MAX_CONVERT_MS;
  while (!isReady(item)) {
    if (hasFailed(item)) return "google_refused";
    if (Date.now() > giveUpAt) return "converting";
    await sleep(15_000);
    const now = await list(token, session);
    item = now.find((other) => other.id === item.id) ?? item;
  }
  for (let tries = 1; ; tries++) {
    const response = await fetch("/api/photos/copy", {
      method: "POST",
      body: JSON.stringify({ key, token, baseUrl: item.mediaFile.baseUrl }),
    }).catch(() => null);
    // 404: an earlier try got through and only its answer was lost, or the user removed it.
    if (response?.ok || response?.status === 404) return null;
    const problem = (await response?.json().catch(() => null))?.problem;
    if (problem === "expired") throw new Problem("expired");
    if (problem === "too_big" || problem === "too_long") return problem;
    if (problem && problem !== "busy") return "google_refused";
    // A lost connection or a locked phone is nobody's fault, and doesn't use up a try.
    if (!navigator.onLine || document.hidden) tries--;
    while (!navigator.onLine || document.hidden) await sleep(1000);
    if (tries === MAX_TRIES) return "google_refused";
    await sleep(5000 * Math.max(tries, 1));
  }
}
