// The statuses in the database, in words people see.
const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  ingesting: "Preparing files",
  analyzing: "Preparing files",
  notes_ready: "Ready for you",
  cut_ready: "Ready to watch",
  exporting: "Making your video",
  done: "Done",
  failed: "Something went wrong",
};

export const statusLabel = (status: string) => STATUS_LABELS[status] ?? "Draft";

export const reelsLeftText = (left: number, quota: number) =>
  `${left} of ${quota} reels left this month`;

const PROBLEMS: Record<string, string> = {
  bad_title: "Give your reel a name of up to 100 characters.",
  consent_required: "Please tick both boxes to continue.",
  quota_reached: "You've used all your reels for this month.",
};

/** The refusals that create_project() raises and the form can explain. */
export const projectProblem = (code: unknown) =>
  typeof code === "string" && Object.hasOwn(PROBLEMS, code)
    ? PROBLEMS[code]
    : undefined;

export const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
