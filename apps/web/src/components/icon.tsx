const PATHS = {
  device:
    "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Zm4 14V8m-3 3 3-3 3 3",
  photos:
    "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm-1 14 6-5 4 3 3-3 4 4M9 10h.01",
  folder:
    "M3 6a2 2 0 0 1 2-2h4l2 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
  song: "M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm11-2a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
  check: "m5 12 5 5 9-10",
  back: "m15 5-7 7 7 7",
  next: "m9 5 7 7-7 7",
  close: "M6 6l12 12M18 6 6 18",
  cut: "M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12M9 6a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm0 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
} as const;

export function Icon({
  name,
  className = "size-6",
}: {
  name: keyof typeof PATHS;
  className?: string;
}) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={name === "check" ? 3.5 : 2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d={PATHS[name]} />
    </svg>
  );
}

/** What a way to add files looks like, inside its button. */
export function SourceLabel({
  icon,
  title,
  text,
}: {
  icon: keyof typeof PATHS;
  title: string;
  text: string;
}) {
  return (
    <>
      <span className="rounded-xl bg-tint p-2.5 text-main">
        <Icon name={icon} />
      </span>
      <span>
        {title}
        <span className="block text-sm font-normal text-soft">{text}</span>
      </span>
    </>
  );
}
