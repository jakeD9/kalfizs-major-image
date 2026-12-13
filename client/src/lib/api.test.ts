import { expect, it } from "vitest";

import { mediaUrl } from "./api";

it("keeps folder separators and encodes URL punctuation in map names", () => {
  expect(mediaUrl("Act #1/Where?.png")).toBe("/media/Act%20%231/Where%3F.png");
});
