# R06: shared multi-agent federation

This first increment adds an independent, durable, bounded group conversation ledger
to the existing private Motes SQLite database. It does not replace the existing
provider runtime or execute external requests. Provider/account/agent IDs are separate;
account IDs are local labels, never credentials. The CLI is for the trusted local operator.

## Local manual smoke test

    python federation.py register gpt1 openai account1 cli
    python federation.py register gpt2 openai account2 cli
    python federation.py register claude anthropic free manual
    python federation.py register gemini google paid manual
    echo Review the architecture | python federation.py start gpt1 claude gemini gpt2
    python federation.py show ROUND_ID
    echo First answer | python federation.py reply ROUND_ID gpt1 1
    python federation.py show ROUND_ID

Use the printed ID in place of ROUND_ID. The next participant receives the
ordered transcript by operator copy/paste; each participant can respond once
per round, maximum eight. An identical replay is idempotent. Closing stops new replies.
A new round requires explicit operator initiation. No claims of live provider connectivity.

## Next increments

1. Transport interface: request/response IDs, independent session bindings, leases,
   timeout, quota and explicit opt-in to sharing conversation text with each provider.
2. Official CLI/API and Dots adapters where available; manual Claude free participant.
   Browser transport is metadata only until authorized access and compatibility are verified.
   Do not extract cookies, bypass rate limits or automate unsupported consumer access.
3. Integrate authenticated admin UI, Slack/Telegram group message ingress, outbox
   and deduplication. Agent outputs are untrusted data; they cannot authorize tools.
4. Add role selection, workboard task proposals and independent acceptance;
   permission-scoped executor, no recursive autonomous fanout.
5. End-to-end acceptance with separate real accounts and explicit authorized transports.
