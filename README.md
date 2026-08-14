# email-cli

Read, search, and send mail from the terminal — **stdlib only**, zero dependencies, JSON on stdout.

Built to be driven by scripts and AI agents: every command prints machine-readable output, nothing interactive, nothing hidden.

## Why

Most mail CLIs pull in a framework. This one is a single Python file using `imaplib`/`smtplib`/`email` — nothing to install beyond Python, trivially auditable, works anywhere Python 3.9+ runs.

## Install

```bash
# direct script (no install)
curl -O https://raw.githubusercontent.com/ArihantDeva/email-cli/main/email_cli.py
chmod +x email_cli.py

# or as a package
pip install git+https://github.com/ArihantDeva/email-cli
# -> provides the `email-cli` command
```

## Auth

Credentials live in a JSON file **outside** the repo. Default path: `~/.config/email-cli/auth.json` (override with `--auth` or `$EMAIL_CLI_AUTH`).

```json
{
  "gmail-a1": { "user": "you@gmail.com", "password": "app-password", "host": "imap.gmail.com" },
  "gmail-a2": { "user": "you@other.com", "password": "app-password", "host": "imap.gmail.com" }
}
```

Any IMAP/SMTP host works; Gmail app passwords are the tested path. Keep the file `chmod 600` and never commit it.

## Usage

```bash
email-cli accounts --json                        # list configured accounts
email-cli list --account a1 --limit 10 --json    # inbox rows: id, date, from, subject
email-cli read 14616 --account a1                # full message as JSON (body included)
email-cli search "interview" --since 2026-08-01  # search subject/from/body
email-cli send --to x@y.z --subject "Hi" --body "..." --account a1
email-cli send --to x@y.z --subject "Hi" --body-file report.md --dry-run
```

Notes:

- `--auth PATH` must come **before** the subcommand: `email-cli --auth ~/auth.json list`.
- `list`/`search` default to the last N messages; combine `--all` with `--since` to scan the whole mailbox.
- `--job` filters to job-search mail via a built-in keyword list (editable in the source).

## Security

- Secrets live only in your auth file — never in code, never in output.
- `send` requires `--to`/`--subject` explicitly; `--dry-run` prints what would be sent without connecting to SMTP.
- This tool is a thin wrapper over the standard library; review the ~180-line source if you plan to trust it with your mailbox.

## License

MIT. Built and maintained by [Arihant Deva](https://github.com/ArihantDeva) — originally written to automate a personal agent harness, released publicly 2026-08.
