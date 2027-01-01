import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import {
  projectProblem,
  reelsLeftText,
  statusLabel,
} from "../src/lib/projects";

const root = new URL("../../../", import.meta.url);
const sql = (name: string) =>
  readFileSync(new URL(`supabase/migrations/${name}`, root), "utf8");

test("every refusal the database raises has an explanation", () => {
  const raised = [
    ...sql("20270101100000_projects.sql").matchAll(/raise exception '(\w+)'/g),
  ];
  const codes = raised
    .map((match) => match[1])
    .filter((code) => code !== "not_invited");
  expect(codes).toHaveLength(3);
  for (const code of codes) expect(projectProblem(code), code).toBeDefined();
});

test("unknown problems are not shown", () => {
  expect(projectProblem("constructor")).toBeUndefined();
  expect(projectProblem(["quota_reached"])).toBeUndefined();
});

test("people see plain words, not database statuses", () => {
  expect(statusLabel("notes_ready")).toBe("Ready for you");
  expect(reelsLeftText(2, 3)).toBe("2 of 3 reels left this month");
});
