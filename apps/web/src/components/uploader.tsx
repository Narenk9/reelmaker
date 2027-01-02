"use client";

import AwsS3 from "@uppy/aws-s3";
import Uppy, {
  type Body,
  type Meta,
  type UppyEventMap,
  type UppyFile,
} from "@uppy/core";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { addFiles, removeFile, sortByTime } from "@/app/projects/actions";
import { useRefresh } from "@/components/auto-refresh";
import { SourceLabel } from "@/components/icon";
import { MediaGrid } from "@/components/media-grid";
import { useSteps, useUpload } from "@/components/steps";
import { useLeaveWarning } from "@/components/use-leave-warning";
import {
  canRemove,
  type Kind,
  KINDS,
  mergeRows,
  ofKind,
  type Picture,
  READY,
  type Row,
  waitingFor,
} from "@/lib/files";
import { PART_BYTES } from "@/lib/storage/parts";
import {
  ACCEPT,
  fileType,
  NOT_UPLOADED,
  UPLOADED,
  uploadProblem,
  WAITING,
} from "@/lib/uploads";

const MAX_TRIES = 5; // For one question to our server.
// For one file without a new part stored. With growing pauses this is over 3 minutes.
const MAX_FILE_TRIES = 10;
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const isVisibleAndOnline = () => navigator.onLine && !document.hidden;

/** Asks our server, trying again when the connection drops or the server fails. */
async function ask(path: string, body: unknown): Promise<Response> {
  for (let tries = 1; ; tries++) {
    const response = await fetch(path, {
      method: "POST",
      body: JSON.stringify(body),
    }).catch(() => null);
    if (response && response.status < 500) return response;
    if (tries === MAX_TRIES) throw new Error(`No answer from ${path}`);
    await sleep(1000 * tries);
  }
}

/** Whether a file is safely stored, or undefined if the server can't be reached. */
async function finished(key: string): Promise<boolean | undefined> {
  const answer = await ask("/api/uploads/finish", { key }).catch(
    () => undefined,
  );
  // 404 means an earlier try got through, and only its answer was lost.
  return answer && (answer.ok || answer.status === 404);
}

function createUppy() {
  return new Uppy().use(AwsS3, {
    limit: 3, // Parts at once, as tested on a phone in SP6.
    shouldUseMultipart: (file) => (file.size ?? 0) > PART_BYTES,
    getChunkSize: () => PART_BYTES,
    generateObjectKey: (file) => String(file.meta.key),
    async signRequest(request) {
      const response = await ask("/api/uploads/sign", request);
      if (!response.ok)
        throw new Error(`Upload link refused: ${response.status}`);
      return response.json();
    },
  });
}

/** Chooses files and sends them straight to private storage, each with its progress. */
export function Uploader({
  projectId,
  saved,
  pictures,
  isSorted,
  hasReel,
  children,
}: {
  projectId: string;
  saved: Row[];
  /** The files that are ready. */
  pictures: Picture[];
  /** Whether the user has put them in their own order. */
  isSorted: boolean;
  hasReel: boolean;
  /** Other ways to add files. */
  children?: ReactNode;
}) {
  const refresh = useRefresh();
  const { save } = useSteps();
  const [uppy] = useState(createUppy);
  const [rows, setRows] = useState(saved);
  const [lastSaved, setLastSaved] = useState(saved);
  if (saved !== lastSaved) {
    setLastSaved(saved);
    setRows(mergeRows(rows, saved));
  }
  const [refused, setRefused] = useState<{ name: string; problem: string }[]>(
    [],
  );
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [kind, setKind] = useState<Kind>("All");
  useUpload(busy);
  useLeaveWarning(
    busy ? "Your files are still uploading. Leave anyway?" : null,
  );
  const open = useRef(false); // Whether this screen is still showing.

  function sort() {
    if (!confirm("Put all files back in the order they were taken?")) return;
    setFailed(false);
    void save("sort", sortByTime(projectId))
      .catch(() => false)
      .then((worked) => setFailed(!worked));
  }

  const show = (id: string, state: string) =>
    setRows((all) =>
      all.map((row) => (row.id === id ? { ...row, state } : row)),
    );

  // Uppy holds exactly the unfinished files, each named by its id in our database.
  useEffect(() => {
    const tries = new Map<string, number>();
    open.current = true;
    let screenLock: Promise<WakeLockSentinel | undefined> | undefined;

    function keepScreenOn() {
      screenLock ??= navigator.wakeLock
        ?.request("screen")
        .catch(() => undefined);
    }
    function letScreenSleep() {
      void screenLock?.then((lock) => lock?.release());
      screenLock = undefined;
    }

    /** Checks that the whole file arrived. Asks for as long as there is no answer. */
    async function finish({ id, name, meta }: UppyFile<Meta, Body>) {
      show(name, WAITING);
      const answer = await finished(String(meta.key));
      if (!uppy.getState().files[id]) return; // Removed in the meantime.
      if (answer === undefined) {
        await sleep(10_000);
        return finish({ id, name, meta } as UppyFile<Meta, Body>);
      }
      show(name, answer ? UPLOADED : NOT_UPLOADED);
      uppy.removeFile(id);
    }
    const onProgress: UppyEventMap<Meta, Body>["upload-progress"] = (
      file,
      progress,
    ) => {
      if (!file || !progress.bytesTotal) return;
      show(
        file.name,
        `${Math.floor((100 * progress.bytesUploaded) / progress.bytesTotal)}%`,
      );
    };
    // Only a stored part counts as getting somewhere. Progress events also come from failed tries.
    const onPart: UppyEventMap<Meta, Body>["s3-multipart:part-uploaded"] = (
      file,
    ) => {
      tries.delete(file.id);
    };
    const onSuccess: UppyEventMap<Meta, Body>["upload-success"] = (file) => {
      if (file) void finish(file);
    };
    const onError: UppyEventMap<Meta, Body>["upload-error"] = async (file) => {
      if (!file) return;
      const count = (tries.get(file.id) ?? 0) + 1;
      tries.set(file.id, count);
      if (count >= MAX_FILE_TRIES) {
        show(file.name, NOT_UPLOADED);
        uppy.removeFile(file.id);
        return;
      }
      show(file.name, WAITING);
      await sleep(4000 * count);
      if (isVisibleAndOnline()) retry(file.id);
    };
    const onRemoved: UppyEventMap<Meta, Body>["file-removed"] = (file) => {
      tries.delete(file.id);
      if (uppy.getFiles().length > 0) return;
      letScreenSleep();
      setBusy(false);
      void refresh(); // Otherwise the Back button shows the list from before.
    };
    function retry(id: string) {
      if (uppy.getState().files[id]?.error)
        uppy.retryUpload(id).catch(() => {});
    }

    // Phones pause uploads when the page is left, and a lost connection fails them.
    function resume() {
      if (document.hidden) letScreenSleep();
      if (!isVisibleAndOnline() || uppy.getFiles().length === 0) return;
      keepScreenOn();
      for (const file of uppy.getFiles()) retry(file.id);
    }

    uppy.on("upload", keepScreenOn);
    uppy.on("upload-progress", onProgress);
    uppy.on("s3-multipart:part-uploaded", onPart);
    uppy.on("upload-success", onSuccess);
    uppy.on("upload-error", onError);
    uppy.on("file-removed", onRemoved);
    document.addEventListener("visibilitychange", resume);
    window.addEventListener("online", resume);
    return () => {
      // Leaving the page inside the app. Without this screen nobody would finish the files.
      open.current = false;
      uppy.cancelAll();
      letScreenSleep();
      uppy.off("upload", keepScreenOn);
      uppy.off("upload-progress", onProgress);
      uppy.off("s3-multipart:part-uploaded", onPart);
      uppy.off("upload-success", onSuccess);
      uppy.off("upload-error", onError);
      uppy.off("file-removed", onRemoved);
      document.removeEventListener("visibilitychange", resume);
      window.removeEventListener("online", resume);
    };
  }, [uppy, refresh]);

  async function choose(list: FileList) {
    const files = [...list];
    setBusy(true);
    setFailed(false);
    const answers = await addFiles(
      projectId,
      files.map((file) => ({
        name: file.name,
        type: fileType(file),
        bytes: file.size,
      })),
    ).catch(() => null);
    if (!open.current) return;
    if (!answers) {
      setFailed(true);
      setBusy(uppy.getFiles().length > 0);
      return;
    }

    const problems: typeof refused = [];
    const ready: (Row & { file: File; key: string })[] = [];
    answers.forEach((answer, i) => {
      const file = files[i]!;
      if ("problem" in answer) {
        problems.push({
          name: file.name,
          problem: uploadProblem(answer.problem),
        });
      } else if (!uppy.getFiles().some((known) => known.name === answer.id)) {
        ready.push({ ...answer, file, name: file.name, state: WAITING });
      }
    });
    setRefused(problems);

    const known = new Set(rows.map((row) => row.id));
    const ids = new Set(ready.map((row) => row.id));
    setRows((all) => [
      ...all.filter((row) => !ids.has(row.id)),
      ...ready.map(({ id, name, state }) => ({ id, name, state })),
    ]);
    void refresh(); // The reel would leave these out for now, and the page says so.
    await Promise.all(
      ready.map(async ({ id, key, file }) => {
        // A file chosen again may have arrived just before the page was closed.
        if (known.has(id) && (await finished(key))) {
          show(id, UPLOADED);
          return refresh();
        }
        // Meanwhile the screen may have closed, or the same file may have been chosen again.
        if (!open.current || uppy.getFiles().some((other) => other.name === id))
          return;
        uppy.addFile({
          name: id,
          type: fileType(file),
          data: file,
          meta: { key },
        });
      }),
    );
    if (!open.current) return;
    setBusy(uppy.getFiles().length > 0);
    uppy.upload().catch(() => {});
  }

  async function remove(id: string) {
    if (!(await removeFile(id).catch(() => false))) return setFailed(true);
    setRows((all) => all.filter((row) => row.id !== id));
    void refresh(); // The reel may no longer leave anything out.
    const file = uppy.getFiles().find((known) => known.name === id);
    if (file) uppy.removeFile(file.id);
  }

  const unready = rows.filter((row) => row.state !== READY);
  const waiting = waitingFor(rows);
  return (
    <div className="flex flex-col gap-4 md:h-full">
      <h2 className="md:sr-only">Photos and videos</h2>
      <div className="grid items-start gap-3 md:grid-cols-3">
        <label className="tile focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-blue-600">
          <SourceLabel
            icon="device"
            title="This device"
            text="Choose photos and videos"
          />
          <input
            className="sr-only"
            type="file"
            multiple
            accept={ACCEPT}
            onChange={(event) => {
              const { files } = event.target;
              if (files?.length) void choose(files);
              event.target.value = ""; // So the same file can be chosen again.
            }}
          />
        </label>
        {children}
      </div>
      <div className="flex flex-col gap-3 empty:hidden">
        {busy && (
          <p className="card">
            Keep this page open while your files upload. If you leave, the
            upload pauses and continues when you come back.
          </p>
        )}
        {failed && <p role="alert">Something went wrong. Please try again.</p>}
        {refused.length > 0 && (
          <ul role="alert" className="flex flex-col gap-1">
            {refused.map(({ name, problem }, i) => (
              <li key={i} className="break-words">
                <b>{name}</b>: {problem}
              </li>
            ))}
          </ul>
        )}
        {waiting && (
          <p role="status" className="font-semibold">
            {waiting}
          </p>
        )}
        <FileList rows={unready.filter(canRemove)} onRemove={remove} />
        {unready.some((row) => !canRemove(row)) && (
          <details>
            <summary className="link">Show files</summary>
            <FileList rows={unready.filter((row) => !canRemove(row))} />
          </details>
        )}
      </div>
      <div className="flex flex-col gap-3 md:min-h-72 md:flex-1">
        {pictures.length > 0 ? (
          <>
            <div className="flex flex-wrap items-center gap-2">
              {KINDS.map((name) => (
                <button
                  key={name}
                  aria-pressed={name === kind}
                  className="chip"
                  onClick={() => setKind(name)}
                >
                  {name} {ofKind(pictures, name).length}
                </button>
              ))}
              {isSorted && (
                <button className="link md:ml-auto" onClick={sort}>
                  Sort by time
                </button>
              )}
            </div>
            <p className="text-soft">
              Hold a picture and drag it to another place. The reel follows this
              order. Click a video to trim it. Untick anything you don&apos;t
              want in it.
              {hasReel &&
                " This changes the next reel you make. To move shots in the reel you have, go to Your reel."}
            </p>
            {/* On a wide screen only the pictures scroll, and the rest stays in sight. */}
            <div className="md:min-h-0 md:flex-1 md:overflow-y-auto md:rounded-2xl md:border-2 md:border-line md:p-3">
              <MediaGrid
                pictures={pictures}
                kind={kind}
                projectId={projectId}
              />
            </div>
          </>
        ) : (
          <p className="card grid place-items-center py-16 text-center text-soft md:flex-1">
            Your photos and videos will show up here.
          </p>
        )}
      </div>
    </div>
  );
}

function FileList({
  rows,
  onRemove,
}: {
  rows: Row[];
  onRemove?: (id: string) => Promise<void>;
}) {
  if (!rows.length) return null;
  return (
    <ul className="flex flex-col gap-2">
      {rows.map(({ id, name, state }) => (
        <li
          key={id}
          className="flex justify-between gap-3 border-b border-line py-2 text-sm"
        >
          <span className="min-w-0 break-words">{name}</span>
          <span className="flex max-w-[50%] shrink-0 flex-col items-end text-right tabular-nums">
            {state}
            {onRemove && (
              <button
                className="link"
                aria-label={`Remove ${name}`}
                onClick={() => void onRemove(id)}
              >
                Remove
              </button>
            )}
          </span>
        </li>
      ))}
    </ul>
  );
}
