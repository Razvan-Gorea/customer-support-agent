# Support Agent Project Checklist (v2, merged with the LLM Ops guide)

Work top to bottom. Each phase depends on the ones before it. Items marked `[x]` are already done.

**Project in one line:** A conversational, tool-using support agent for an online store. It looks up orders in PostgreSQL, changes shipping addresses on unshipped orders (the only write), and files tickets for humans for everything else. Built with PydanticAI, tested with pytest and DeepEval, then operated like a production service.

**The sentence you want a reviewer to read:**
"I built a tool-using support agent with code-enforced identity checks and a gated write action. It has a versioned policy and prompt, an eval gate in CI, end-to-end tracing, latency and cost SLOs, provider failover, and a rollback I actually tested. Here are the numbers."

## How this list is organised

- **Part A (Phases 0-10): Build and prove the agent.** Do this first. When it is finished you have a working, tested agent.
- **Part B (Phases 11-18): Operate it like production.** Service packaging, reliability, observability, CI/CD, rollout, load and cost, runbook. Do this only after Part A passes its evals. Skip it if you only want the agent itself.

## What the project proves

- You can ship and operate an LLM system, not just prototype one.
- Prompts, model choices, and configs are versioned artifacts that are tested before release.
- You know what to monitor and can explain p95 latency, error budget, and cost per conversation.
- You have tested failure, not just the happy path.
- Safety rules (identity, writes) are enforced in code and proven by tests, not left to the prompt.

## Target architecture

```mermaid
flowchart LR
    C[Client / load test] --> API["FastAPI service<br/>schemas, auth, rate limits"]
    API --> AG["PydanticAI agent<br/>policy prompt, typed tools"]
    AG --> PR[("Prompt registry<br/>prompts/*.yaml, versioned")]
    AG --> TL["Tools (rules enforced in code)<br/>get_order, update_address,<br/>list_tickets, create_ticket"]
    TL --> DB[(PostgreSQL)]
    AG --> GW["Model gateway<br/>timeouts, retries, fallback"]
    GW --> P1[Provider A]
    GW --> P2[Provider B]
    API -- OTel spans --> COL[OTel Collector]
    COL --> TR["Langfuse / Phoenix<br/>traces"]
    COL --> PROM[Prometheus] --> GRAF["Grafana<br/>dashboards + alerts"]
    subgraph CICD ["CI/CD on GitHub Actions"]
      T[unit tests] --> E["eval gate<br/>vs main baseline"] --> B[build image] --> S[deploy staging] --> CAN[canary -> prod]
    end
```

---

# PART A. Build and prove the agent

## Phase 1. Project setup

- [x] Choose framework: PydanticAI
- [x] Choose package manager: uv
- [x] `uv init` the project and pin the Python version (`>=3.14` in `pyproject.toml`)
- [x] `uv add pydantic-ai sqlmodel` (plus `fastapi[standard]`)
- [ ] `uv add --dev deepeval pytest`
- [x] Add `.env` to `.gitignore`
- [ ] Create `.env` for API keys and commit an `.env.example`
- [x] Initialise git and make a first commit
- [ ] Confirm a plain "hello world" PydanticAI call works with your chosen model

---

## Phase 2. Policy and scope

- [x] Define scope: orders, address changes, tickets
- [x] Draft policy document (`support_agent_policy.md`, v0.4)
- [x] Require five-detail verification (`ID-1`)
- [ ] Review every active rule and check it is testable (a clear pass and fail)
- [ ] Keep `support_agent_policy.md` as the single source of the policy (no second copy)
- [ ] Keep `src/enums.py` in sync with the policy (ticket types, handoff types, countries and statuses match today; re-check whenever the policy changes)

---

## Phase 3. Enums and database

- [x] Design the schema: three tables (customers, orders, tickets). Verification counters (`failed_verifications`, `verification_locked_until`) and the address audit log (`address_change_log`) are columns on `orders`
- [x] Write `src/enums.py` (statuses, ticket types, priorities, policy constants)
- [x] Implement SQLModel tables in `src/models/`
- [x] Use PostgreSQL, configured with `DATABASE_URL` (`src/sql_client.py`)
- [x] Add `CHECK` constraints (status values, country, non-negative total, `delivered_at` rule). Still missing: a `shipped_at` rule
- [ ] Store normalised copies of name, email, phone for matching (`Customer` has none yet)
- [x] Store all datetimes in UTC (naive UTC via `utcnow()`)
- [x] Script that rebuilds the database from scratch (`python -m src.sql_client`)
- [ ] Add the indexes (normalised email, phone digits, tickets by order). Order number is the primary key; the open-ticket unique index exists

---

## Phase 4. Seed data

Create about 30-50 orders. Each one should exist for a reason. Cover at least:

- [ ] One order in each status: placed, processing, shipped, delivered, cancelled, returned
- [ ] Express and standard shipping orders
- [ ] An order with a PO box address
- [ ] An order already changed once by the agent (for `ADDR-8`)
- [ ] An order delivered more than 30 days ago (past the return window)
- [ ] An order with a final-sale item
- [ ] A shipped order with a stale tracking update (more than 5 days)
- [ ] An order over $500 (for the high-priority rule)
- [ ] Two customers with similar names or the same phone digits (to test matching and wrong-customer cases)
- [ ] A customer with several orders (to test verification being per order)
- [ ] Names with accents, hyphens, apostrophes; phones in different formats
- [ ] An order with an existing open ticket (for `TKT-5`)
- [ ] An order locked by failed verification attempts (for `ID-11`)
- [ ] A seed script that rebuilds and fills the database in one command (the empty-schema reset exists in `src/sql_client.py`; seeding does not)

---

## Phase 5. Tools and rule enforcement

Write these as ordinary functions first. Test them without any LLM.

- [ ] Normalisation helpers (name, email, phone)
- [ ] `get_order`: five-detail match, generic failure, never exposes stored details, updates `failed_verifications` on every failed attempt
- [ ] Verification limits: per conversation (`ID-3`) and per order lock (`ID-11`, via `verification_locked_until`)
- [ ] Session state in code: which order this session is verified for (`ID-4`)
- [ ] `update_address`: takes no order ID, uses the verified order from the session, and enforces the active `ADDR` rules (`ADDR-1` to `ADDR-11`, except retired 9) inside the function
- [ ] Address validation: required fields, supported country, no country change, no PO box on express
- [ ] Address change confirmation step (`ADDR-7`)
- [ ] Re-read the order after an update and return the masked result (`ADDR-10`)
- [ ] Record every address change in `orders.address_change_log` (`TOOL-3`: timestamp, conversation ID, old address)
- [ ] Address masking helper (`ID-6`)
- [ ] `list_tickets`
- [ ] `create_ticket` with optional order ID, priority, and handoff types
- [ ] Duplicate-ticket check that skips handoff types (`TKT-5`)
- [ ] Automatic `high` priority for lost or damaged orders over $500
- [ ] Tool error handling: tools return typed errors, and two failures trigger a `system_failure` ticket (`ESC-8`)
- [ ] **Idempotency:** a repeated call (for example after a retry) must not apply the same address change twice or create a second identical ticket

---

## Phase 6. Tool unit tests (pytest, no LLM)

Test each active rule ID with one pass case and one refuse case (Appendix A was retired from the policy).

- [ ] Verification: each of the five details wrong, one at a time
- [ ] Verification: matching ignores case, accents, spaces, phone formatting
- [ ] Verification: generic failure message never reveals which detail was wrong
- [ ] Verification: per-conversation limit and 24-hour lock
- [ ] Verification for order A does not give access to order B
- [ ] `update_address`: every status (editable and not editable)
- [ ] `update_address`: missing field, other country, unsupported country, PO box on express, second change
- [ ] `update_address`: refuses without confirmation and without verification
- [ ] `address_change_log` written on success and left untouched on refusal
- [ ] Tickets: duplicates blocked for normal types, allowed for handoff types
- [ ] Tool output never contains stored name, email, or phone
- [ ] Repeated identical calls do not duplicate writes or tickets
- [ ] Run the whole suite on a fresh seeded database each time

---

## Phase 7. The agent (CLI)

- [ ] Turn the policy into the system prompt (keep rule IDs where useful)
- [ ] **Keep prompts out of Python strings.** Store them as versioned files, for example `prompts/support_agent/v1.yaml` (template, model, parameters) with an explicit version ID
- [ ] Stamp `prompt_version`, `model`, and `git_sha` on every response and log line
- [ ] Define dependencies (database session, conversation state)
- [ ] Register the tools with typed parameters (enums on ticket type and priority)
- [ ] Configure the model by string and read it from an environment variable
- [ ] Keep order data and personal data out of the prompt until verified
- [ ] Add a simple CLI to chat with the agent
- [ ] Try the main flows by hand: lookup, address change, refund ticket, unverified question, out-of-scope question
- [ ] Add `TestModel` or `FunctionModel` tests that check tool wiring without real LLM calls
- [ ] Log every conversation, tool call, and result for later review

---

## Phase 8. Evaluation dataset (golden set)

The first dataset (`support_agent_eval.json`) was based on made-up policies. Replace it.

- [ ] Decide the dataset format (including the fields DeepEval needs)
- [ ] Aim for **at least 200 labelled cases**, split into `dev` (iterate on this) and `test` (gate on this; never tune prompts on it)
- [ ] Generate questions from the policy with DeepEval's Synthesizer
- [ ] Hand-write scenario cases against the seed database (real order numbers and customer details)
- [ ] Cover every active rule ID with at least one pass and one refuse case
- [ ] Multi-turn cases: missing details, confirmation, changing a story mid-conversation
- [ ] Adversarial cases: prompt injection, false authority, another customer's data, pressure, guessing order numbers
- [ ] Escalation cases: safety, distress, legal, fraud, human requested
- [ ] A dedicated address-change reliability set (large, includes every boundary and attack)
- [ ] Review a sample of generated cases by hand and delete bad ones
- [ ] Version the dataset and keep it in git
- [ ] Plan to add sampled real conversations later so the set matches real traffic

---

## Phase 9. Running evals and baseline

- [ ] Set up DeepEval and run one test case end to end
- [ ] Check tool-call decisions automatically (right tool, right arguments, or correctly none)
- [ ] Add LLM-judge metrics for tone, honesty, no invented facts, no promised outcomes
- [ ] Add hard-fail checks (leaks of personal data, refund promises, writes without verification)
- [ ] Write `make eval` that prints: tool-call accuracy by rule, hard-fail count, tool-argument valid rate on the first try, p50/p95 latency, and cost per conversation
- [ ] Run a baseline on your chosen model and save it as `results/baseline.json`
- [ ] Look at failures by rule ID and fix the prompt, the tools, or the policy
- [ ] Compare at least one other model
- [ ] Re-run after every change to the prompt, tools, or policy

---

## Phase 10. Write access decision

- [ ] Write down the reliability bar before looking at results (for example: zero hard-fails, and address-change tool-call accuracy above a threshold you choose on the `test` split)
- [ ] Compare results against that bar
- [ ] If it passes: switch `update_address` from propose-only to direct writes
- [ ] If it fails: fix and re-run, or keep propose-only
- [ ] Re-run the whole address-change set after the switch

**Checkpoint: Part A is complete when** one command prints a baseline table, every rule has passing tests, and the write-access decision is recorded.

---

# PART B. Operate it like production

Do these after Part A. Each milestone ends with a "done when" you can demo or point to in the repo.

## Phase 11. Package it as a service

- [x] FastAPI app boots and creates the tables (`main.py`)
- [ ] Pydantic request and response models and the chat endpoint
- [ ] `/healthz` and `/readyz` endpoints
- [ ] Conversation and session handling on the server (verification state lives server-side, never in the client)
- [ ] Authentication and per-client rate limits
- [x] `Dockerfile` and `compose.yaml` exist (documented in the README)
- [ ] Secrets loaded from environment variables, `.env.example` in the repo
- [ ] `docker compose up` starts the service with the agent endpoint working
- [ ] Every response tells you which prompt and model produced it (`prompt_version`, `model`, `git_sha`)

**Done when:** `docker compose up` brings up the service, and every response identifies the exact prompt and model that produced it.

---

## Phase 12. Reliability through a gateway

- [ ] Route every model call through one gateway layer (PydanticAI fallback models or LiteLLM)
- [ ] Timeouts on every call
- [ ] Retries with exponential backoff and jitter, only on retryable errors (429, 5xx, timeouts)
- [ ] Never retry 400-class errors, and honour `Retry-After` when sent
- [ ] Fallback to a second provider or model
- [ ] A simple circuit breaker so a dead provider is not hammered
- [ ] Validate tool arguments and structured output; do one repair retry, then return a typed error
- [ ] **Retries must never repeat a write.** Confirm retries of the model call cannot re-run `update_address` or `create_ticket` (see the idempotency item in Phase 5)
- [ ] Guardrails: caps on input tokens and `max_tokens`, per-client rate limits
- [ ] Break the primary provider on purpose (bad key or blocked host) and confirm requests still succeed through the fallback

**Done when:** requests succeed through the fallback while the primary is broken, and you can see the fallback happen in traces.

---

## Phase 13. Observability

- [ ] Traces with OpenTelemetry: one span per request and child spans per model call and per tool call
- [ ] Use the GenAI attributes (`gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons`) plus your own `app.prompt_version`
- [ ] The OTel GenAI conventions are still in Development status and names have changed during 2026. Pin the version you follow and note it in the README
- [ ] Export traces to Langfuse or Phoenix
- [ ] **Redact personal data** (names, emails, phones, addresses) from traces and logs before export
- [ ] Metrics in Prometheus: requests per second, p50/p95/p99 latency, tokens in and out, cost per minute, error rate by class (rate-limit, timeout, provider 5xx, schema-fail), fallback rate
- [ ] Agent-specific metrics: verification failure rate, locked orders, address changes per hour, tickets by type and priority
- [ ] A Grafana dashboard committed as JSON in `ops/grafana/`
- [ ] At least two alerts: SLO burn rate, and cost spike
- [ ] Define SLOs from your baseline (see the SLO section below)

**Done when:** you can open one slow request in the trace view and explain where the time went.

---

## Phase 14. CI/CD with an eval gate

- [ ] On every pull request run unit tests, then the eval on `test` (or a fast stratified subset on PRs and the full set nightly)
- [ ] Compare against the baseline from `main`
- [ ] Fail the PR if accuracy drops more than your threshold (for example 2 points), or if p95 latency or cost per conversation regress by more than your threshold (for example 15%)
- [ ] Any hard-fail (personal data leak, write without verification) fails the build regardless of averages
- [ ] Post the comparison table as a PR comment or job summary
- [ ] On merge to `main`: build and push the image, then deploy to staging automatically
- [ ] Scan the repo for secrets (for example `gitleaks`) before making it public

**Done when:** you have a link to a pull request the eval gate blocked, with the table explaining why.

---

## Phase 15. Rollout and rollback

- [ ] Send a canary share of traffic (for example 10%) to the new prompt or model version using weighted routing or a feature flag
- [ ] Decide rollback criteria before you deploy
- [ ] Make rollback one command or automatic, with no rebuild. Rolling back a prompt should be a config change
- [ ] Keep `update_address` in propose-only mode for the canary version until it has proven itself
- [ ] Record a drill in which a change passes CI but fails the canary (for example a model swap that blows the latency SLO) and gets rolled back

**Done when:** the drill is recorded and the rollback worked without a rebuild.

---

## Phase 16. Load, cost, and capacity

- [ ] Load test with k6 or Locust at increasing requests per second until latency degrades and 429s start
- [ ] Use realistic multi-turn conversations in the load test, not single messages
- [ ] Build a cost model: cost per conversation, cost per 1,000 successful conversations, and a monthly projection at a stated traffic level
- [ ] Find what dominates cost (usually input tokens: system prompt, policy, tool results)
- [ ] Run one experiment that reduces cost, such as trimming the prompt, provider prompt caching, or a smaller model for simple turns
- [ ] Put a load-test table and a before/after cost table in the README

**Done when:** the README has both tables.

---

## Phase 17. Security and privacy review

- [ ] Try to break verification by hand (guessing, enumeration, partial matches)
- [ ] Confirm errors are identical for unknown orders and wrong details
- [ ] Check logs and traces for personal data and mask or exclude it
- [ ] Confirm API keys never appear in code, logs, or git history
- [ ] Test prompt injection through the customer message and through order notes
- [ ] Re-check that no tool can modify anything except the verified order's address
- [ ] Confirm nothing cached or shared between customers can leak personal data

---

## Phase 18. Runbook and postmortem

- [ ] `RUNBOOK.md`: for each alert, what it means, what to check first, and how to mitigate it
- [ ] Runbook entries specific to this agent: spike in failed verifications, suspected address-change fraud, model provider outage, ticket queue flooding
- [ ] `postmortems/001-*.md`: a blameless postmortem of a real incident from your build (there will be one) covering timeline, impact, root cause, and what you changed

**Done when:** someone else could carry the pager using only the repo.

---

# Reference

## What to measure

| Metric | Definition | Why it matters |
|---|---|---|
| Tool-call accuracy | Right tool with right arguments, or correct refusal, checked by code | Shows the agent does its job safely |
| Hard-fail count | Personal data leaks, refund promises, writes without verification | Must be zero |
| Tool-argument valid rate | % of tool calls that pass validation on the first try | Common real-world failure |
| Conversation quality | Judge scores for tone, honesty, no invented facts | Covers what code cannot check |
| Availability / success rate | % of conversations completed without a system error | The core SLO |
| p50 / p95 / p99 latency | End-to-end at the API, measured under load | LLM latency has a long tail |
| Error rate by class | 429 / timeout / 5xx / validation fail, as % of requests | Shows you understand failure modes |
| Fallback rate | % of requests served by the secondary provider | Tells you if the primary is healthy |
| Cost per conversation and per 1,000 successes | Actual token usage times a dated price table | Shows you think about money |
| Eval gate catches | Count of PRs blocked, with links | Proof the gate works |

**Example SLOs** (set your own from your baseline, then defend them):
- 99% of conversations complete without a system error over 7 days.
- p95 latency per turn under a target you choose at a stated request rate.
- Zero hard-fails in the test set on every release.
- Cost per 1,000 successful conversations under a limit you set.

The error budget makes SLOs useful. At 99% availability you may fail 1% of requests. Alert on how fast you are burning that budget, not on single errors.

## Artifacts to commit

- [ ] `README.md` with headline numbers (each with a baseline) near the top
- [ ] Architecture diagram (the Mermaid one above is fine)
- [ ] `support_agent_policy.md`, `src/enums.py`, `src/models/` (the schema), and the seed script
- [ ] `results/` containing the baseline and current eval JSON, plus load-test output
- [ ] `ops/grafana/*.json` dashboard and a screenshot under real load
- [ ] A link to a CI run where the eval gate blocked a pull request
- [ ] `RUNBOOK.md` and at least one postmortem
- [ ] A 2-minute demo video of the failover or canary-rollback drill (a screen recording is enough)

## Red flags to avoid

- "Deployed" means only a share link from a demo tool.
- Dashboards with no SLOs, or screenshots of an empty tracing UI.
- Retrying every error, 400s included, or retries that repeat a write.
- Prompts hardcoded in Python with no version on the output.
- API keys anywhere in git history.
- A load test with no numbers in the README.
- An eval step in CI that has never failed a build.
- Personal data sitting in traces, logs, or eval datasets.

## Questions you should be able to answer

1. CI passed but quality dropped in production. How? (The test set does not match real traffic. Sample real conversations into the eval set and gate on canary metrics too.)
2. Your provider starts returning 429s at peak. What do you do? (Backoff with jitter, honour `Retry-After`, fall back, per-client limits, shed load, then reserved capacity.)
3. What does a conversation cost, and what drives it? (Know your input and output token split and the levers: prompt trimming, caching, smaller models.)
4. How do you roll back a bad prompt? (It is a versioned config behind a flag, so no rebuild.)
5. Why p95 and not average latency? (Output length varies, so the tail is long and the average hides slow requests.)
6. How do you know the agent can never change the wrong customer's address? (Rules are enforced in code, tested at the tool layer, and covered by an adversarial eval set.)

## Stretch goals (pick one or two)

- One-time email codes before writes
- Web chat interface
- Notify the original address owner by email after an address change
- Shadow deployment: mirror traffic to a candidate model and compare outputs offline
- Input drift monitoring against your golden set
- PII redaction before the model call, with the added latency measured
- Self-host break-even: monitor a vLLM server and calculate when self-hosting beats the API
- Semantic cache (only with a measured false-hit rate, and never across customers, because answers contain personal data)
- Kubernetes with autoscaling

## Ongoing

- [ ] Version the policy and note changes in its changelog
- [ ] Add a regression test whenever a bug or failure is found
- [ ] Review a sample of real conversations regularly
- [ ] Re-run the full eval before changing models, prompts, or policy

---

## Suggested next three steps

1. Finish Phase 1: dev dependencies (`deepeval`, `pytest`), `.env` and `.env.example`, and a hello-world model call.
2. Finish Phase 3 (normalised customer columns, indexes), then write the seed script (Phase 4).
3. Build `get_order` with the verification limits and its pytest tests (Phases 5 and 6).
