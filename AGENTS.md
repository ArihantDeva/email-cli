# email-cli — AGENTS.md

## Purpose

Zero-dependency Python CLI for reading, searching, and sending mail over
IMAP/SMTP with app passwords. Machine-readable (JSON on stdout) so scripts
and AI agents can drive it. Public repo (`github.com/ArihantDeva/email-cli`),
installed locally at `~/Repos/email-cli`. The harness references it as one
of two mail CLIs — see Gotchas for the sibling.

## Structure map

```
email_cli.py         single module (~230 lines): argparse CLI + IMAP/SMTP
test_email_cli.py    stdlib unittest — offline helpers only (dec, since_arg,
                     fmt_date, JOB_RE); no network, no auth file
pyproject.toml       setuptools packaging; entry point email-cli → email_cli:main
README.md            full explanation (this repo's deep doc)
AGENTS.md            this file (operational contract)
LICENSE              MIT
.gitignore           excludes auth/venv artifacts
.pi-subagents/artifacts/   original build-session trail (input/output/transcript)
```

## Entry points

- CLI command: `email-cli <accounts|list|read|search|send> [opts]` (or
  `python3 email_cli.py ...`). `--auth` goes **before** the subcommand.
- Python API: `import email_cli` — helpers `dec`, `since_arg`, `fmt_date`,
  `body_text`, `creds`, `connect`, constant `JOB_RE`.

## How to run / test

```bash
python3 -m unittest test_email_cli.py -v   # offline unit tests (pass)
```

Manual smoke (needs `~/.config/email-cli/auth.json` with a `gmail-*` key —
do NOT create one with real secrets unless asked; `--dry-run` sends are the
safe path):

```bash
email-cli --auth /path/to/auth.json accounts --json
email-cli --auth /path/to/auth.json list --limit 5 --json
email-cli --auth /path/to/auth.json send --to x@y.z --subject test --body hi --dry-run
```

## Conventions observed

- stdlib only (`argparse`, `imaplib`, `smtplib`, `email`, `json`); no
  third-party imports, ever (that's the point of the project).
- Output discipline: **stdout = machine data, stderr = human progress**
  ("sent"). All data paths emit JSON (single objects, or arrays with
  `--json`; default list/search is tab-separated rows).
- Errors: `sys.exit("message")` with non-zero status; exit messages are
  terse and actionable.
- Account naming: `gmail-<id>` keys; `--account a1` shorthand maps to
  `gmail-a1` inside `creds()`.
- Batch pattern: IMAP search returns ids, fetch in slices of 50 with
  `BODY.PEEK[...]` (never marks messages read), `finally: m.logout()`.
- Dates: `--since` takes `YYYY-MM-DD`, converted to IMAP `dd-Bbb-yyyy`.
- Tests: one file, unittest, offline-only — keep it that way; never add a
  live-mailbox test (would require secrets in CI).

## Gotchas / warnings

- **`--auth` is pre-subcommand only.** `email-cli list --auth ...` silently
  treats it as unknown-arg error; documented form is
  `email-cli --auth PATH <subcommand>`.
- **Auth keys must start with `gmail-`.** `accounts` filters on that prefix
  and `creds()` exits if the resolved key is missing. A typo'd key =
  confusing "no creds for gmail-x" on a host that actually has `x`.
- **SMTP host is hardcoded to `smtp.gmail.com:587` STARTTLS.** Per-account
  `host` fields only affect IMAP. Sending via a non-Gmail SMTP requires a
  source change.
- **`list`/`search --limit` semantics**: last-N of the first `--limit`
  server results, not a full scan; `--limit 0` = unlimited.
- **`send` order**: plan JSON prints to stdout *before* the SMTP
  transaction (both dry-run and real). Consumers must not treat stdout as
  post-send evidence — "sent" is on stderr.
- **Sibling CLI**: `~/Repos/cli-email/` is a separate, private mail tool
  (keyring-stored app passwords, venv at `.venv/bin/email`). The harness
  global rules reference cli-email as the primary mail route. Verify which
  tool a task expects before changing either repo.
- **Secrets**: auth JSON lives outside the repo (`~/.config/email-cli/`).
  Never add a sample auth file with real-looking passwords; never print
  password values. `.gitignore` already excludes the auth path — keep it
  that way.

## Naming-convention observations (noted, NOT fixed)

- Repo `email-cli` / command `email-cli` / module `email_cli.py` —
  mixed dash (repo/CLI) and underscore (module) styling, matching the
  py-modules packaging (PEP 8 module names can't take dashes). Script name
  differs from module name by design; `import email_cli` is the stable API.
- Auth keys `gmail-a1/a2/...` — sequential per-service ids; `--account`
  takes the numeric suffix or the full key.
- Helper names are terse verbs (`dec`, `creds`, `connect`, `body_text`,
  `since_arg`, `fmt_date`) — no `get_`/`util` prefixes.
