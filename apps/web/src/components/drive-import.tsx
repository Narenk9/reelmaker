"use client";

import { type FormEvent, useState, useTransition } from "react";
import { importDrive } from "@/app/projects/actions";
import { SourceLabel } from "@/components/icon";
import {
  type DriveImport,
  driveProblem,
  importSummary,
  refusal,
} from "@/lib/drive";

/** Copies a shared Google Drive folder into the project, without the user's phone. */
export function DriveFolder({
  projectId,
  last,
}: {
  projectId: string;
  last: DriveImport | null;
}) {
  const [problem, setProblem] = useState<string | null>(null);
  const [asking, startAsking] = useTransition();

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const link = String(new FormData(event.currentTarget).get("link"));
    startAsking(async () => {
      setProblem(await importDrive(projectId, link).catch(() => "failed"));
    });
  }

  if (last?.state === "running")
    return (
      <p role="status">
        Copying your files from Google Drive… You can leave this page.
      </p>
    );
  const failed = problem ?? (last?.state === "failed" ? last.problem : null);
  return (
    <div className="flex flex-col gap-3">
      <details open={!!problem || undefined}>
        <summary className="tile">
          <SourceLabel
            icon="folder"
            title="Google Drive"
            text="Paste a link to a folder"
          />
        </summary>
        <form onSubmit={submit} className="mt-3 flex flex-col gap-3">
          <label className="flex flex-col gap-1 font-semibold">
            Link to the folder
            <input
              className="field"
              name="link"
              type="url"
              inputMode="url"
              autoComplete="off"
              placeholder="https://drive.google.com/…"
              required
            />
          </label>
          <p>
            Set the folder to “Anyone with the link” in Google Drive first.
            Until you turn that off again, anyone who has the link can see your
            files.
          </p>
          <button disabled={asking} className="btn">
            Copy from Google Drive
          </button>
        </form>
      </details>
      {failed && <p role="alert">{driveProblem(failed)}</p>}
      {last?.state === "done" && !problem && (
        <p role="status">{importSummary(last)}</p>
      )}
      {!!last?.refused?.length && (
        <ul className="flex flex-col gap-1">
          {last.refused.map(({ name, problem }, i) => (
            <li key={i} className="break-words">
              <b>{name}</b>: {refusal(problem)}
            </li>
          ))}
          {!!last.unnamed && <li>And {last.unnamed} more.</li>}
        </ul>
      )}
    </div>
  );
}
