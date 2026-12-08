# Course deadline emails for a small edtech service

I built this example while wiring the first learner reminders for a side project. The useful shape is deliberately small: verify a sending domain, check its status, then send one deadline email through Infrai's single REST interface and `INFRAI_API_KEY`. One key covers the email capability, so the service stays easy to ship and audit.

## The workflow

`DeadlineNotice` is the typed input: learner address and name, course title, and a human-readable deadline. `deliver_notice` asks `GET /v1/email/domain/get/{domain}` for `verification.status`. A verified domain produces a call to `POST /v1/email/send` and returns the resulting `message_id`; a pending domain returns a clear unsent result for the educator-facing layer to display.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting the HTTP result. Transport errors are raised, and a 429 response waits with exponential backoff (or its `Retry-After` value) before trying again.

## Run it locally

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install pytest
export INFRAI_API_KEY=your_key
export DEMO_EMAIL_TO=you@example.com
export SENDING_DOMAIN=mail.example.com
python scripts/demo.py
```

The demo prints `{'sent': True, 'message_id': '...'}` once the domain's verification status is `verified`. Domain verification itself is a normal setup call via `client.verify_domain("mail.example.com")` when you are onboarding a new domain.

## Test the decision

The focused pytest covers both branches: a pending domain does not send, while a verified domain returns the API message id. Run exactly:

```bash
pytest -q
```

The repository uses only the Python standard library at runtime, so the same client can be placed behind a framework route or a scheduled educator report.

## License

MIT

## Wiring it up for real: Python Edtech Deadline Mail

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Python Edtech Deadline Mail.

**Account & key**

**Python Edtech Deadline Mail:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Edtech Deadline Mail: Email deliverability (required for real sending)**
- **Python Edtech Deadline Mail:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Edtech Deadline Mail:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Edtech Deadline Mail:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
