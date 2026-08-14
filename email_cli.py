#!/usr/bin/env python3
"""email-cli — read/search/send mail via IMAP/SMTP app passwords from ~/.pi/agent/auth.json.

Accounts are named gmail-a1, gmail-a2, ... in the auth file (any IMAP/SMTP host works;
Gmail app passwords are the tested path).
Usage:
  email-cli accounts
  email-cli list [--account a1] [--since YYYY-MM-DD] [--limit N] [--job] [--all] [--json]
  email-cli read <MSGID> [--account a1] [--raw]
  email-cli search <text> [--account a1] [--since YYYY-MM-DD] [--limit N] [--job]
  email-cli send --to x@y.z --subject S --body T | --body-file F [--account a1] [--dry-run]
Output is JSON on stdout (one line per list row unless --json wraps).
"""
import argparse, email, imaplib, json, os, re, smtplib, sys
from email.header import decode_header, make_header
from email.mime.text import MIMEText

AUTH = os.environ.get("EMAIL_CLI_AUTH") or os.path.expanduser("~/.config/email-cli/auth.json")
HOST = {"imap": "imap.gmail.com", "smtp": "smtp.gmail.com"}
JOB_RE = re.compile(r"interview|hirevue|application|candidate|assessment|offer|recruit|careers?|talent|workday|greenhouse|lever|icims|smartrecruiters|hudson river|jpmorgan|bank of america|citadel|two sigma|deshaw|jane street|blackrock|imc|houlihan|five rings|tower research|jump trading|morgan stanley|goldman", re.I)


def creds(acct):
    a = json.load(open(AUTH))
    key = f"gmail-{acct}" if not acct.startswith("gmail-") else acct
    v = a.get(key)
    if not v:
        sys.exit(f"no creds for {key} in {AUTH}")
    return v


def dec(s):
    try:
        return str(make_header(decode_header(s)))
    except Exception:
        return s or ""


def body_text(msg):
    for part in msg.walk():
        if part.get_content_type() == "text/plain" and part.get_payload():
            try:
                return part.get_payload(decode=True).decode("utf-8", "ignore").strip()
            except Exception:
                pass
    return ""


def since_arg(s):
    from datetime import datetime
    return datetime.strptime(s, "%Y-%m-%d").strftime("%d-%b-%Y")


def connect(acct):
    c = creds(acct)
    m = imaplib.IMAP4_SSL(c.get("host", HOST["imap"]), 993)
    m.login(c["user"], c["password"])
    m.select("INBOX")
    return m, c


def fmt_date(s):
    try:
        return email.utils.parsedate_to_datetime(s).astimezone().isoformat()
    except Exception:
        return s or ""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--auth", help="path to auth JSON (default: $EMAIL_CLI_AUTH or ~/.config/email-cli/auth.json)")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("accounts", help="list configured accounts")
    pa.add_argument("--json", action="store_true")

    pl = sub.add_parser("list", help="list inbox messages")
    pl.add_argument("--account", default="a1")
    pl.add_argument("--since", help="YYYY-MM-DD")
    pl.add_argument("--limit", type=int, default=50)
    pl.add_argument("--job", action="store_true", help="only job-related mail")
    pl.add_argument("--all", action="store_true", help="search whole inbox (needed with --since)")
    pl.add_argument("--json", action="store_true", help="single JSON array")

    pr = sub.add_parser("read", help="read one message by id")
    pr.add_argument("id")
    pr.add_argument("--account", default="a1")
    pr.add_argument("--raw", action="store_true")

    ps = sub.add_parser("search", help="search subject/from/body")
    ps.add_argument("text")
    ps.add_argument("--account", default="a1")
    ps.add_argument("--since")
    ps.add_argument("--limit", type=int, default=20)
    ps.add_argument("--job", action="store_true")
    ps.add_argument("--json", action="store_true")

    pe = sub.add_parser("send", help="send mail")
    pe.add_argument("--to", required=True)
    pe.add_argument("--subject", required=True)
    pe.add_argument("--body")
    pe.add_argument("--body-file")
    pe.add_argument("--account", default="a1")
    pe.add_argument("--dry-run", action="store_true")

    a = p.parse_args()
    global AUTH
    if getattr(a, "auth", None):
        AUTH = os.path.expanduser(a.auth)
    if a.cmd == "accounts":
        data = json.load(open(AUTH))
        out = [{"key": k, "user": v.get("user"), "host": v.get("host")}
               for k, v in sorted(data.items()) if k.startswith("gmail-")]
        print(json.dumps(out, indent=1) if a.json else "\n".join(f"{k}: {v['user']}" for k, v in sorted(
            (o["key"], o) for o in out)))
        return

    m, c = connect(a.account)
    try:
        if a.cmd in ("list", "search"):
            crit = []
            if getattr(a, "since", None):
                crit.append(f'SINCE "{since_arg(a.since)}"')
            if a.cmd == "search":
                crit.append(f'TEXT "{a.text}"')
            st, data = m.search(None, *crit) if crit else m.search(None, "ALL")
            ids = data[0].split()
            if getattr(a, "limit", None) and a.limit > 0:
                ids = ids[-a.limit:]
            rows = []
            for i in range(0, len(ids), 50):
                batch = ids[i:i + 50]
                st, d = m.fetch(b",".join(batch), "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                for part in d:
                    if not isinstance(part, tuple):
                        continue
                    em = email.message_from_bytes(part[1])
                    subj, fr = dec(em.get("Subject")), dec(em.get("From"))
                    if getattr(a, "job", False) and not JOB_RE.search(subj + " " + fr):
                        continue
                    rows.append({"id": part[0].split()[0].decode(), "date": fmt_date(em.get("Date")),
                                 "from": fr, "subject": subj,
                                 "job_related": bool(JOB_RE.search(subj + " " + fr))})
            rows.sort(key=lambda r: r["date"])
            if a.json:
                print(json.dumps(rows, indent=1))
            else:
                for r in rows:
                    print(f"{r['id']}\t{r['date'][:19]}\t{r['from'][:45]}\t{r['subject'][:70]}")
        elif a.cmd == "read":
            st, d = m.fetch(a.id, "(BODY.PEEK[])")
            if st != "OK" or not d or not isinstance(d[0], tuple):
                sys.exit(f"no message {a.id}")
            em = email.message_from_bytes(d[0][1])
            if a.raw:
                sys.stdout.buffer.write(d[0][1])
            else:
                print(json.dumps({"id": a.id, "date": fmt_date(em.get("Date")), "from": dec(em.get("From")),
                                  "to": dec(em.get("To")), "subject": dec(em.get("Subject")),
                                  "body": body_text(em)}, indent=1))
        elif a.cmd == "send":
            if a.body_file:
                body = open(a.body_file).read()
            else:
                body = a.body or ""
            msg = MIMEText(body)
            msg["Subject"], msg["From"], msg["To"] = a.subject, c["user"], a.to
            print(json.dumps({"from": c["user"], "to": a.to, "subject": a.subject,
                              "body_len": len(body), "dry_run": a.dry_run}))
            if not a.dry_run:
                s = smtplib.SMTP(HOST["smtp"], 587, timeout=30)
                s.ehlo(); s.starttls(); s.ehlo()
                s.login(c["user"], c["password"])
                s.sendmail(c["user"], [a.to], msg.as_string())
                s.quit()
                print("sent", file=sys.stderr)
    finally:
        m.logout()


if __name__ == "__main__":
    main()
