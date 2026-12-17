# Installing this harness configuration for Claude Code

Follow the [Claude and Agy setup](../README.md#claude-code-and-agy) for the
current profile. `claude/CLAUDE.md` imports the shared `AGENTS.md`.
`claude/settings.json` selects the model, sets compaction windows, runs Rex
at session start and enables the Simple English and Percy plugins.
Use `/status` and `/plugins` to check the result in Claude Code.

## Optional files

The current settings do not activate the old status line or notification
scripts. To use the optional role cards, skills, scripts or shared prompts,
back up and move aside any existing destinations first. Link only the
items you want:

```fish
ln -s ~/.config/agents/claude/agents         ~/.claude/agents
ln -s ~/.config/agents/claude/skills         ~/.claude/skills
ln -s ~/.config/agents/claude/hooks          ~/.claude/hooks
ln -s ~/.config/agents/claude/statusline.sh  ~/.claude/statusline.sh
ln -s ~/.config/agents/prompts               ~/.claude/commands
```

To run a script, also register it in your local settings. The tables below
describe possible mappings, not the list of enabled plugins.

## What replaces the pi packages

Claude Code has built-in equivalents for much of the pi package list; the rest
ports as skills or needs rework (see the `docs/claude-compat-*.md` plans for
my own extensions).

| pi package | In Claude Code |
|---|---|
| `ghoseb/pi-askuserquestion` | Built-in `AskUserQuestion` tool. |
| `pi-subagents` (npm) | Built-in subagents (`~/.claude/agents/*.md`, Task tool, background tasks, worktree isolation) and the Workflow tool. |
| `championswimmer/pi-context-{prune,usage}`, `pi-cache-graph` | Built-in `/context`, microcompaction, and context display in the status line data. |
| `Whamp/pi-read-map` | Built-in `Read` handles large files (offset/limit); no port needed. |
| `ghoseb/pi-damage-control` | `permissions.deny` rules in `settings.json` + `PreToolUse` hooks for anything fancier. |
| `dbachelder/pi-btw` | No direct equivalent; use multiple sessions/tabs or background subagents. |
| `mattleong/pi-better-openai` | N/A (OpenAI-specific). `/fast` exists natively for Opus. |
| `pi-intercom` (npm) | No direct equivalent; agent teams/channels cover parts of it. |
| `pi-interactive-shell` (npm) | Mostly unneeded (Claude Code has background shells); cheat-sheet skills can be linked if missed. |
| `nicobailon/visual-explainer`, `unravel-proposal-creator` | Installed as plugins from their GitHub marketplaces. |
| `pasky/chrome-cdp-skill`, `davebcn87/pi-autoresearch` | Installed as plugins from local forks (`~/src/pasky/...`, `~/src/davebcn87/...`) after adding `.claude-plugin` manifests there. |
| `unravel-team/dafny-estimation` | Installed from the local checkout (`~/src/unravel-team/...`) after adding its missing `marketplace.json` there; switch the marketplace source to GitHub once that commit is pushed. |
| `vedang/*` (caveman, humanizer, rote-skills, pi-adr, pi-boomerang, pi-prompt-history, pi-quizme, pi-ralph-loop, pi-review-code, pi-simplify-code, pi-watcher) | See `docs/claude-compat-*.md` migration plans. |

## pi → Claude Code surface map (reference)

| pi (`~/.pi/agent/`) | Claude Code (`~/.claude/`) |
|---|---|
| `AGENTS.md` context file | `CLAUDE.md` |
| `APPEND_SYSTEM.md` | No equivalent (use output styles or CLAUDE.md) |
| `settings.json` | `settings.json` (different schema) |
| `extensions/*.ts` (event API) | Hooks (`settings.json`), statusline script, skills, MCP servers, plugins |
| `skills/` | `skills/` (same SKILL.md standard) |
| `prompts/*.md` templates | `commands/*.md` (or skills) |
| `agents/*.md` (pi-subagents) | `agents/*.md` (built-in, different frontmatter) |
| `packages` in settings | Plugins + marketplaces |
| `themes/`, `keybindings.json` | `/config` theme; `keybindings.json` (different format) |
| `models.json` custom providers | N/A (Anthropic models; `ANTHROPIC_BASE_URL`/gateways for routing) |
