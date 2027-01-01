const TYPES: Record<string, string> = {
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  heic: "image/heic",
  heif: "image/heif",
  png: "image/png",
  webp: "image/webp",
  mp4: "video/mp4",
  mov: "video/quicktime",
};
export const ACCEPT = Object.values(TYPES).join(",");

/** Some phones leave the type empty or unknown, so then the name decides. Ingest checks the contents. */
export const fileType = ({ name, type }: { name: string; type: string }) =>
  (Object.values(TYPES).includes(type)
    ? type
    : TYPES[name.split(".").pop()!.toLowerCase()]) ?? type;

const PROBLEMS: Record<string, string> = {
  type: "This file type isn't supported.",
  empty: "This file is empty.",
  too_many: "Not added. A reel can have up to 200 files.",
  too_big: "Not added. A reel can have up to 4 GB of files.",
  already_added: "Already added.",
};
export const uploadProblem = (code: string) =>
  PROBLEMS[code] ?? "Something went wrong.";

export const UPLOADED = "Uploaded";
export const WAITING = "Waiting";
export const NOT_UPLOADED = "Not uploaded. Choose it again.";
