import type { Act } from "@reelmaker/schemas";
import { expect, expectTypeOf, test } from "vitest";
import { GET } from "../src/app/health/route";

test("health reports ok", async () => {
  await expect(GET().json()).resolves.toEqual({ status: "ok" });
});

test("generated schema types are importable", () => {
  expectTypeOf<Act["moment_ids"]>().toEqualTypeOf<string[]>();
});
