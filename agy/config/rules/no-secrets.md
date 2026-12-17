---
trigger: always_on
---

# Protect Credentials and Environment Variables

Never dump or print process environment variables (do not run `env`, `printenv`, `set`, `export -p`, or echo variables whose names
contain `KEY`, `TOKEN`, `SECRET`, `PASSWORD`, or `CREDENTIAL`).

Never read, print, or copy secret files such as `.env*`, `*.pem`, `*.key`, `~/.ssh/*`, `~/.pgpass`, or `~/.git-credentials`. If a
command needs a secret from the environment, let the command read the variable directly without printing its value to stdout or logs.
