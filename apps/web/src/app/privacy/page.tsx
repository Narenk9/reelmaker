import type { Metadata } from "next";
import { connection } from "next/server";

export const metadata: Metadata = { title: "Privacy · reelmaker" };

const KEPT = [
  [
    "Your uploaded photos, videos and music, the working copies we make, and where faces are in them",
    "7 days after you last work on the project. You can extend this once by 7 days",
  ],
  ["Finished reels", "90 days. We email you 7 days before they are deleted"],
  ["Your account", "Until you delete it"],
];

const SERVICES = [
  ["Supabase", "Sign-in and database"],
  ["Cloudflare R2", "Stores your files privately"],
  ["Modal", "Makes your reel"],
  ["Vercel", "Runs the website"],
  ["Resend", "Sends emails"],
  ["Sentry", "Tells us about errors, without file names or email addresses"],
  ["Google", "Signs you in, if you choose Google"],
];

function Table({ head, rows }: { head: [string, string]; rows: string[][] }) {
  return (
    <table className="w-full text-left">
      <thead>
        <tr>
          {head.map((cell) => (
            <th key={cell} className="border-b py-2 pr-3">
              {cell}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row[0]} className="align-top">
            {row.map((cell) => (
              <td key={cell} className="border-b py-2 pr-3">
                {cell}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** The owner approved this text. Change it only with their approval. */
export default async function Privacy() {
  await connection(); // Reads the setting at run time, not when the image is built.
  const email = process.env.CONTACT_EMAIL;
  if (!email) throw new Error("Set CONTACT_EMAIL (see .env.example)");
  const h2 = "mt-4 text-lg font-semibold";
  return (
    <main className="mx-auto flex max-w-prose flex-col gap-3 p-6">
      <h1 className="text-2xl font-semibold">Your photos, your reel</h1>
      <p>
        Reelmaker turns your trip photos and videos into a short reel. It is a
        small, invite-only project run by Naren. We don’t sell your data, show
        ads, or use your photos to train AI.
      </p>

      <h2 className={h2}>What we keep</h2>
      <ul className="list-disc pl-5">
        <li>Your email address and the name you choose.</li>
        <li>
          The photos and videos you upload. Your original files can include
          where and when they were taken.
        </li>
        <li>
          The reels you make, and a record of actions such as agreeing to the
          consent text or deleting a project.
        </li>
      </ul>

      <h2 className={h2}>How long we keep it</h2>
      <Table head={["What", "Kept for"]} rows={KEPT} />
      <p>
        Once your photos and videos are deleted, you can’t edit or re-export
        that reel. Download it first.
      </p>

      <h2 className={h2}>Who can see it</h2>
      <p>
        Your projects are visible only to you inside the app. Naren runs the
        service and can reach stored files when something needs fixing.
      </p>

      <h2 className={h2}>Services that help us run reelmaker</h2>
      <Table head={["Service", "What it does"]} rows={SERVICES} />
      <p>These services may store or process data outside India.</p>

      <h2 className={h2}>Delete your data</h2>
      <p>
        You can delete a project at any time. Deleting your account removes
        everything within 24 hours, except a minimal record that the deletion
        happened. Copies in backups take longer to disappear.
      </p>

      <h2 className={h2}>Questions</h2>
      <p>
        Write to{" "}
        <a className="underline" href={`mailto:${email}`}>
          {email}
        </a>
        .
      </p>
    </main>
  );
}
