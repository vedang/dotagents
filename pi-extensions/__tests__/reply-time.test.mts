import { afterEach, expect, setSystemTime, test } from "bun:test";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import replyTime from "../reply-time.ts";

const reply = {
  role: "assistant",
  timestamp: 1000,
  content: [{ type: "text", text: "Done" }],
};
const tui = { mode: "tui" };

function setup() {
  const handlers = new Map();
  const renderers = new Map();
  const pi: Pick<ExtensionAPI, "on" | "registerEntryRenderer"> = {
    on(name, handler) {
      handlers.set(name, handler);
      return () => handlers.delete(name);
    },
    registerEntryRenderer: (name, renderer) => renderers.set(name, renderer),
  };
  replyTime(pi as ExtensionAPI);
  return {
    messageEnd: handlers.get("message_end"),
    turnEnd: handlers.get("turn_end"),
    render: renderers.get("reply-time"),
  };
}

afterEach(() => setSystemTime());

test("keeps earlier entries and records generation time before slow tools", () => {
  const { messageEnd, turnEnd } = setup();
  const message = {
    ...reply,
    content: [...reply.content, { type: "toolCall" }],
    durationMs: 8000,
  };
  const earlier = { type: "custom", customType: "other" };
  setSystemTime(9500);
  messageEnd({ message }, tui);
  setSystemTime(69000);
  expect(turnEnd({ message, entries: [earlier] }, tui)).toEqual({
    entries: [
      earlier,
      { type: "custom", customType: "reply-time", data: { at: 9000 } },
    ],
  });
});

test("uses only this turn's assistant message end when duration is absent", () => {
  const { messageEnd, turnEnd } = setup();
  const event = { message: reply, entries: [] };
  setSystemTime(9300);
  messageEnd(event, tui);
  setSystemTime(69000);
  messageEnd({ message: { role: "toolResult" } }, tui);
  expect(turnEnd(event, tui).entries[0].data.at).toBe(9300);
  expect(turnEnd(event, tui)).toBeUndefined();
});

test.each([
  ["tui", { ...reply, content: [{ type: "thinking", thinking: "Hmm" }] }],
  ["tui", { ...reply, content: [{ type: "toolCall" }] }],
  ["tui", { ...reply, content: [{ type: "text", text: "  \n" }] }],
  ["tui", { ...reply, role: "user" }],
  ["rpc", reply],
  ["print", reply],
])("skips %s: %j", (mode, message) => {
  const { messageEnd, turnEnd } = setup();
  const event = { message: { ...message, durationMs: 1 }, entries: [] };
  messageEnd(event, { mode });
  expect(turnEnd(event, { mode })).toBeUndefined();
});

test("renders saved local time in dim 24-hour format or nothing without data", () => {
  const { render } = setup();
  const theme = { fg: (color: string, text: string) => `${color}:${text}` };
  const at = new Date(2026, 11, 17, 0, 3, 8).getTime();
  expect(render({ data: { at } }, {}, theme).render(40)[0].trim()).toBe(
    "dim:00:03:08",
  );
  expect(render({}, {}, theme)).toBeUndefined();
});
