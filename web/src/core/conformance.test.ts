import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { ReorderBuffer, UnreadTracker } from "./pulse";

const here = dirname(fileURLToPath(import.meta.url));
const v = JSON.parse(readFileSync(resolve(here, "../../../conformance/vectors.json"), "utf-8"));

describe("conformance", () => {
  it("reorder buffer matches", () => {
    const buf = new ReorderBuffer(1);
    v.arrivals.forEach((seq: number, i: number) => {
      expect(buf.receive(seq)).toEqual(v.delivered_per_arrival[i]);
    });
  });
  it("unread matches", () => {
    const ut = new UnreadTracker();
    let idx = 0;
    for (const op of v.unread_ops) {
      if (op.op === "mark_read") ut.markRead(op.user, op.channel, op.seq);
      else expect(ut.unread(op.user, op.channel, op.head)).toBe(v.unread_results[idx++]);
    }
  });
});
