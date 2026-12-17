import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";

export default function replyTime(pi: ExtensionAPI) {
  const kind = "reply-time";
  const clock = new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  let observedEnd: number | undefined;

  // Tool execution can delay turn_end long after the reply finishes.
  pi.on("message_end", ({ message }, ctx) => {
    if (ctx.mode === "tui" && message.role === "assistant") {
      observedEnd = Date.now();
    }
  });

  pi.on("turn_end", ({ message, entries }, ctx) => {
    const fallback = observedEnd;
    observedEnd = undefined;
    if (ctx.mode !== "tui" || message.role !== "assistant") return;
    if (!message.content.some((b) => b.type === "text" && b.text.trim()))
      return;

    const at =
      message.durationMs === undefined
        ? fallback
        : message.timestamp + message.durationMs;
    if (at === undefined) return;
    return {
      entries: [...entries, { type: "custom", customType: kind, data: { at } }],
    };
  });

  pi.registerEntryRenderer<{ at: number }>(kind, (entry, _options, theme) => {
    if (!entry.data) return;
    return new Text(theme.fg("dim", clock.format(entry.data.at)), 0, 0);
  });
}
