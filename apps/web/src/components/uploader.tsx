"use client";

import AwsS3 from "@uppy/aws-s3";
import Uppy from "@uppy/core";
import { useEffect, useRef, useState } from "react";
import { addFiles } from "@/app/projects/actions";
import { PART_BYTES } from "@/lib/storage/parts";
import { ACCEPT, fileType, uploadProblem } from "@/lib/uploads";

type Row = { id: string; name: string; state: string };

const MAX_TRIES = 5;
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
}: {
  projectId: string;
  saved: Row[];
}) {
  const [uppy] = useState(createUppy);
  const [rows, setRows] = useState(saved);
  const [refused, setRefused] = useState<{ name: string; problem: string }[]>(
    [],
  );
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const tries = useRef(new Map<string, number>());

  useEffect(() => {
    const show = (id: string, state: string) =>
      setRows((all) =>
        all.map((row) => (row.id === id ? { ...row, state } : row)),
      );
    const unfinished = () => uppy.getFiles().length > 0;
    let lock: WakeLockSentinel | undefined;

    const offs = [
      listen("upload-progress", (file, progress) => {
        if (!file || !progress.bytesTotal) return;
        tries.current.delete(file.name);
        show(
          file.name,
          `${Math.floor((100 * progress.bytesUploaded) / progress.bytesTotal)}%`,
        );
      }),
      listen("upload-success", async (file) => {
        if (!file) return;
        const id = file.name;
        const done = await ask("/api/uploads/finish", {
          key: file.meta.key,
        }).catch(() => null);
        // 404 means an earlier try got through, and only its answer was lost.
        const ok = done?.ok || done?.status === 404;
        show(id, ok ? "Uploaded" : "Not uploaded. Choose it again.");
        uppy.removeFile(file.id);
        if (!unfinished()) stop();
      }),
      listen("upload-error", async (file) => {
        if (!file) return;
        const count = (tries.current.get(file.name) ?? 0) + 1;
        tries.current.set(file.name, count);
        show(
          file.name,
          count < MAX_TRIES ? "Waiting" : "Not uploaded. Choose it again.",
        );
        if (count >= MAX_TRIES) {
          uppy.removeFile(file.id);
          tries.current.delete(file.name);
          if (!unfinished()) stop();
          return;
        }
        await sleep(4000);
        if (isVisibleAndOnline()) retry(file.id);
      }),
    ];

    function listen<
      K extends "upload-progress" | "upload-success" | "upload-error",
    >(event: K, handler: Parameters<typeof uppy.on<K>>[1]) {
      uppy.on(event, handler);
      return () => uppy.off(event, handler);
    }
    function retry(id: string) {
      if (uppy.getState().files[id]?.error)
        uppy.retryUpload(id).catch(() => {});
    }
    function stop() {
      setBusy(false);
      lock?.release().catch(() => {});
      lock = undefined;
    }
    // Phones pause uploads when the page is left, and a lost connection fails them.
    async function resume() {
      if (!unfinished() || !isVisibleAndOnline()) return;
      for (const file of uppy.getFiles()) retry(file.id);
      if (!lock || lock.released) {
        lock = await navigator.wakeLock
          ?.request("screen")
          .catch(() => undefined);
      }
    }
    function warn(event: BeforeUnloadEvent) {
      if (unfinished()) event.preventDefault();
    }
    uppy.on("upload", resume);
    document.addEventListener("visibilitychange", resume);
    window.addEventListener("online", resume);
    window.addEventListener("beforeunload", warn);
    return () => {
      offs.forEach((off) => off());
      uppy.off("upload", resume);
      document.removeEventListener("visibilitychange", resume);
      window.removeEventListener("online", resume);
      window.removeEventListener("beforeunload", warn);
      stop();
    };
  }, [uppy]);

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
    if (!answers) {
      setFailed(true);
      setBusy(uppy.getFiles().length > 0);
      return;
    }

    const added: Row[] = [];
    const problems: typeof refused = [];
    answers.forEach((answer, i) => {
      const file = files[i]!;
      if ("problem" in answer) {
        problems.push({
          name: file.name,
          problem: uploadProblem(answer.problem),
        });
      } else if (!uppy.getFiles().some((known) => known.name === answer.id)) {
        // The id is the name Uppy knows, because two files can share a real name.
        uppy.addFile({
          name: answer.id,
          type: fileType(file),
          data: file,
          meta: { key: answer.key },
        });
        added.push({ id: answer.id, name: file.name, state: "Waiting" });
      }
    });
    const ids = new Set(added.map((row) => row.id));
    setRows((all) => [...all.filter((row) => !ids.has(row.id)), ...added]);
    setRefused(problems);
    setBusy(uppy.getFiles().length > 0);
    uppy.upload().catch(() => {});
  }

  const uploaded = rows.filter((row) => row.state === "Uploaded").length;
  return (
    <section className="flex flex-col gap-4">
      <label className="cursor-pointer rounded-lg bg-black p-3 text-center font-medium text-white focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-blue-600">
        Choose photos and videos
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
      {busy && (
        <p>
          Keep this page open while your files upload. If you leave, the upload
          pauses and continues when you come back.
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
      {rows.length > 0 && (
        <p role="status">
          {uploaded} of {rows.length} files uploaded
        </p>
      )}
      <ul className="flex flex-col gap-2">
        {rows.map(({ id, name, state }) => (
          <li key={id} className="flex justify-between gap-3 border-b py-2">
            <span className="min-w-0 break-words">{name}</span>
            <span className="shrink-0 text-right tabular-nums">{state}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
