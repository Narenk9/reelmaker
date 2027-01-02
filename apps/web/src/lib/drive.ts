import { uploadProblem } from "./uploads";

/** The last import, as the database keeps it. */
export type DriveImport = {
  state: "running" | "done" | "failed";
  problem?: string;
  copied?: number;
  refused?: { name: string; problem: string }[];
  /** How many more were refused. */
  unnamed?: number;
  /** Whether the folder has more than we look at. */
  more?: boolean;
};

/** The folder in a Google Drive link, or null if it isn't a link to a folder. */
export function parseFolder(
  link: string,
): { folder: string; resourceKey: string | null } | null {
  const url = URL.parse(link.trim());
  if (url?.protocol !== "https:" || url.hostname !== "drive.google.com")
    return null;
  const folder =
    url.pathname.match(/^\/drive\/(?:u\/\d+\/)?folders\/([\w-]+)\/?$/)?.[1] ??
    (url.pathname === "/open" ? url.searchParams.get("id") : null);
  if (!folder || !/^[\w-]{10,100}$/.test(folder)) return null;
  return { folder, resourceKey: url.searchParams.get("resourcekey") };
}

const PROBLEMS: Record<string, string> = {
  bad_link:
    "That isn't a link to a Google Drive folder. In Drive, open the folder's menu and choose Share, then Copy link.",
  not_shared:
    "We can't open that folder. In Drive, set its access to “Anyone with the link”, then try again.",
  nothing_there: "That folder is empty.",
};
export const driveProblem = (code: string | undefined) =>
  PROBLEMS[code ?? ""] ??
  "We couldn't copy everything from Google Drive. Please try again.";

/** Why one file of the folder isn't in the project. */
export const refusal = (code: string) => REFUSALS[code] ?? uploadProblem(code);
const REFUSALS: Record<string, string> = {
  converting: "Google is still converting this video. Choose it again later.",
  too_long:
    "This video is too big to copy from Google Photos. Upload it from your device instead.",
  google_refused: "Google Photos didn't let us copy it.",
  not_downloadable: "Google Drive didn't let us copy it.",
  closed: "This folder isn't shared, so its files are missing.",
};

/** How a finished import went. */
export function importSummary({ copied = 0, refused, more }: DriveImport) {
  const files = copied === 1 ? "1 file is" : `${copied} files are`;
  if (!copied) return "We couldn't use any files from that folder.";
  const rest = more
    ? " The folder has more than we can copy."
    : refused?.length
      ? " Not everything could be copied:"
      : "";
  return `${files} copied from Google Drive. You can turn off sharing now.${rest}`;
}
