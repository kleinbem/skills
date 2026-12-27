# Email Triage Rules

Local, private configuration for the `email-triage` skill (`~/.config/email-triage/rules.md`).
Never store real email bodies or sensitive personal data in git repositories.

## Hard boundaries (never auto-archive, always surface)

- Invoices, receipts requiring reimbursement, tax, banking, and payment notices
- Security alerts, login notifications, and domain/TLS expiry warnings
- Direct personal or work messages from real people
- GitHub security advisories or private vulnerability reports

## Auto-actions (reversible, non-sending, explicitly approved)

Start empty. Add an entry only after approving the exact category unchanged:

<!-- Example once promoted:
- CI/automated notifications from known bots -> archive + mark-read
- Confirmed marketing/newsletter digests -> archive
-->

## Sorting & labeling rules

<!-- Add rules whenever a correction should stick across sessions:
- Label: <LabelName> when <condition>
- Ignore & archive unsolicited AI-generated sales outreach
-->

## Reply style notes

- Keep replies direct, concise, and in Martin's voice.
- Never invent commitments, dates, prices, or policies — insert `[GAP: ...]`.
