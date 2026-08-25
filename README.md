# email-cli

Read, search, and send mail from the terminal — **stdlib only**, zero
dependencies, JSON on stdout. Built to be driven by scripts and AI agents:
every command prints machine-readable output, nothing interactive, nothing
hidden.

Public repo: `github.com/ArihantDeva/email-cli` (origin remote set; up to
date with `origin/main` as of 2026-08-21). Local clone at
`/Users/arihantdeva/Repos/email-cli`.

> Deep-dive note: `AGENTS.md` in this directory is the operational contract
> for agents editing here. This README is the full explanation.

## Why

Most mail CLIs pull in a framework. This one is a single Python file using
`imaplib`/`smtplib`/`email` — nothing to install beyond Python, trivially
auditable, works anywhere Python 3.9+ runs. It was originally written to
automate a personal agent harness (reading job-search mail, sending
follow-ups), then released publicly 2026-08.

## Install

```bash
# direct script (no install)
curl -O https://raw.githubusercontent.com/ArihantDeva/email-cli/main/email_cli.py
chmod +x email_cli.py

# or as a package
pip install git+https://github.com/ArihantDeva/email-cli
# -> provides the `email-cli` command (pyproject.toml [project.scripts] → email_cli:main)
```

## Auth

Credentials live in a JSON file **outside** the repo. Default path:
`~/.config/email-cli/auth.json` (override with `--auth` or
`$EMAIL_CLI_AUTH`; `--auth` must come **before** the subcommand —
`email-cli --auth ~/auth.json list`).

```json
{
  "gmail-a1": { "user": "you@gmail.com", "password": "app-password", "host": "imap.gmail.com" },
  "gmail-a2": { "user": "you@other.com", "password": "app-password", "host": "imap.gmail.com" }
}
```

Key rules (behavior in `email_cli.py`):

- Account keys must start with `gmail-` (that prefix is also how `accounts`
  filters entries). `--account a1` is shorthand for key `gmail-a1`;
  passing the full key works too (`creds()` prefixes non-`gmail-` args).
- Any IMAP/SMTP host works; Gmail app passwords are the tested path.
  SMTP always goes through `smtp.gmail.com:587` STARTTLS (`HOST["smtp"]`
  constant) — per-account SMTP hosts are **not** supported.
- Keep the file `chmod 600` and never commit it.

## Usage

```bash
email-cli accounts --json                        # list configured accounts (key, user, host)
email-cli list --account a1 --limit 10 --json    # inbox rows: id, date, from, subject, job_related
email-cli read 14616 --account a1                # full message as JSON (body included)
email-cli read 14616 --raw                       # raw RFC822 bytes to stdout (no JSON)
email-cli search "interview" --since 2026-08-01  # IMAP TEXT search on subject/from/body
email-cli send --to x@y.z --subject "Hi" --body "..." --account a1
email-cli send --to x@y.z --subject "Hi" --body-file report.md --dry-run
```

Notes (verified against source):

- `--auth PATH` must come **before** the subcommand:
  `email-cli --auth ~/auth.json list`.
- `list`/`search` default to the last N messages (first `--limit` server
  results after any `--since`; use `--limit 0` for no limit). IMAP's
  built-in search is used — no `--all` flag. `search <text>` becomes an
  IMAP `TEXT "<text>"` criterion (subject/from/body), combined with
  `SINCE "<dd-bbb-yyyy>"` when given.
- IDs are server-side sequence numbers; batches of 50 fetched with
  `BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)]` (peek = no \Seen flag).
  Rows are sorted by date. Without `--json`, output is
  `id\tdate\tfrom\tsubject` (truncated columns); `--json` wraps the rows
  in a single array, each row carrying `job_related` too.
- `--job` filters to job-search mail via `JOB_RE` — a keyword regex
  (interview, hirevue, workday, greenhouse, lever, icims, smartrecruiters,
  banks/trading firms: jpmorgan, goldman, citadel, two sigma, de shaw,
  jane street, blackrock, imc, houlihan, five rings, tower research, jump,
  morgan stanley, ...) matched against subject + from. Editable in the
  source (module-level `JOB_RE`).
- `read <id>` fetches `BODY.PEEK[]`; `--raw` writes raw bytes, otherwise
  JSON with `body` = first `text/plain` payload (`body_text()` walks the
  MIME tree, utf-8 decode with ignore). Headers decoded via
  `decode_header`/`make_header` (`dec()`), dates via
  `parsedate_to_datetime` → local-tz ISO (`fmt_date()`).
- `send` requires `--to`/`--subject` explicitly; body from `--body` or
  `--body-file`. **`--dry-run` prints the would-be JSON and never
  connects to SMTP.** Real send: `smtplib.SMTP(smtp.gmail.com:587)` →
  EHLO → STARTTLS → login → sendmail; "sent" goes to stderr. Note the
  dry-run/plan JSON (`from, to, subject, body_len, dry_run`) is printed
  **before** the SMTP transaction in both modes.

## Architecture

Single module, ~230 lines, four layers:

```
email_cli.py
├── constants/config     AUTH path (env → default), HOST {imap,smtp}, JOB_RE
├── helpers              creds()   load auth, map a1 → gmail-a1
│                        dec()     RFC2047 header decode, garbage-safe
│                        body_text() first text/plain payload
│                        since_arg() YYYY-MM-DD → IMAP "dd-Bbb-yyyy"
│                        connect() IMAP4_SSL(host,993) + login + select INBOX
│                        fmt_date() email date → local ISO
├── main()               argparse; subcommands accounts|list|read|search|send
└── __main__ guard       main()
```

Data flow: one IMAP connection (`connect()`), used for list/search/read
batches, always closed via `finally: m.logout()`. SMTP is a separate
connection only in `send` (non-dry-run). Output: stdout = data (JSON or
rows), stderr = progress ("sent"); exit non-zero via `sys.exit` on missing
creds / missing message / bad date.

## Development / tests

```bash
python3 -m unittest test_email_cli.py -v   # offline, no network/auth
# or
python3 test_email_cli.py
```

`test_email_cli.py` is stdlib `unittest`, covers `dec()`, `since_arg()`,
`fmt_date()`, `JOB_RE` matching — all offline helpers. No live-mailbox
tests. Packaging: `pyproject.toml` (setuptools, `py-modules = ["email_cli"]`,
requires-python ≥3.9, MIT).

## Security

- Secrets live only in the auth file — never in code, never in output
  (`accounts` prints key/user/host only).
- `send` requires `--to`/`--subject` explicitly; `--dry-run` prints what
  would be sent without connecting to SMTP.
- This tool is a thin wrapper over the standard library; review the
  ~230-line source if you plan to trust it with your mailbox.

## Relationships to other dirs

- `../cli-email/` — a **different, private** mail tool (Python venv with
  keyring-stored app passwords; the harness references
  `~/Repos/cli-email/.venv/bin/email` as the primary mail CLI). email-cli
  is the public, zero-dependency sibling. When working on the harness's
  mail automation, check which one is actually in use before editing either.
- Grouped under the `_remaining` documentation umbrella
  (`../_remaining/README.md`) with `pi-goal-hardened`, `foo-bar`, `tmp`.

## Gotchas / warnings

- `--auth` position: before the subcommand, not after.
- Account keys must be `gmail-*`; anything else is invisible to `accounts`
  and `creds()` exits with "no creds for ...".
- `list`/`search` limit semantics: last-N of the **first** `--limit` server
  results, not a full scan. `--limit 0` = no limit.
- Dates in `list` rows sort lexically on the ISO string — fine for ISO, but
  remember rows are sorted **after** the server-side limit slice.
- `send` prints the plan JSON before attempting SMTP, then "sent" on
  stderr — capture stdout only for machine output.
- `.pi-subagents/artifacts/` holds the original build session
  (implementer input/output/transcript) — read it for "how was this made".
- `_remaining` umbrella docs note: no `AGENTS.md` existed before
  2026-08-21; this one is new. Tree was clean at doc time (no staged
  changes; branch `main`, up to date with origin).

## License

MIT. Built and maintained by [Arihant Deva](https://github.com/ArihantDeva).
