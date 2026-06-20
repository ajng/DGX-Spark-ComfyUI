# Gmail Pub/Sub Design

## Purpose

Design a phased Gmail Pub/Sub intake and labeling system for OpenClaw that:

- receives near-real-time Gmail change notifications
- processes email with a privacy-tight default posture
- applies additive `claw-*` labels conservatively
- preserves explicit human approval boundaries for risky or noisy actions

This design is for a cautious V1. It is not intended to be a fully autonomous inbox manager.

## Prerequisite

### Secret Retrieval and Service Environment

Before Gmail Pub/Sub work begins, OpenClaw needs reliable secret retrieval at service startup.

Current prerequisite:

- all external credentials used by OpenClaw must be migrated into 1Password-backed runtime environment injection
- OpenClaw must not remain a long-term storage location for those credentials

Why this is a prerequisite:

- Gmail OAuth credentials, Pub/Sub credentials, webhook secrets, and related configuration should not be hand-managed in scattered local files
- OpenClaw needs deterministic access to secrets when started by `systemd`
- if service-level environment injection is flaky, Gmail integration will be unreliable and difficult to debug
- partial migration is not enough if OpenClaw still contains plaintext or duplicated external credentials elsewhere

Required outcome:

- OpenClaw starts under `systemd` with the correct environment populated from 1Password-backed secret sources
- restart behavior is predictable
- credentials can be rotated without ad hoc local edits
- OpenClaw configuration, repo files, and ad hoc local env files do not remain a canonical secret source
- OpenClaw acts as a secret consumer only, not a secret store

Migration target:

- no external service credentials stored directly in OpenClaw config
- no checked-in secrets in repo files
- no duplicated plaintext credentials in workspace-local env files if 1Password is the source of truth
- runtime should fail clearly if required secrets are unavailable

Examples of credentials that should be migrated:

- Gmail OAuth client credentials
- Google Pub/Sub or related Google credentials
- Twilio credentials
- webhook secrets
- future third-party API keys used by OpenClaw workflows

Manual setup and validation required:

- confirm 1Password CLI access works on the host
- confirm the OpenClaw service can inherit required environment variables
- validate restart behavior after secret retrieval changes
- inventory and remove or migrate any existing external credentials currently stored in OpenClaw-managed locations

## Operating Principles

- Privacy first by default
- Deterministic code before LLM use whenever practical
- Additive labels, not forced single-bucket classification
- Human approval before broader write or cleanup actions
- Prefer under-classification over overconfident automation
- No persisted message body storage by default

## Non-Goals for V1

- Automatic unsubscribe execution
- Automatic filter or mute creation without approval
- Full semantic triage of every email
- Long-term storage of message bodies or attachments
- Broad mailbox modification outside agreed `claw-*` labeling

## Success Criteria

### Primary

- Gmail events arrive reliably and are processed idempotently
- Metadata-only persistence works with agreed retention
- Proposed or applied `claw-*` labels are useful and low-noise
- Privacy posture is preserved:
  - 30-day message metadata retention
  - 6-month sender aggregate retention
  - no persisted message body by default

### Secondary

- Clear auditability for why a label or alert was produced
- Easy dry-run mode before live label writes
- Easy disable path for classification, writes, and alerts

## Scope: Version 1

V1 should focus on:

- Gmail watch and Pub/Sub ingestion
- minimal metadata persistence
- conservative classification into:
  - `claw-action`
  - `claw-alert`
  - `claw-review`
  - `claw-unsub`
- sender-level aggregation for pattern detection
- optional dry-run label proposals before live Gmail writes

## Privacy and Trust Model

### OAuth Scope Strategy

Preferred V1 scope posture:

- start as narrowly as possible
- use `gmail.modify` only when label application is intentionally enabled
- avoid broader mailbox control scopes unless a later phase truly requires them

Expected V1 scope needs:

- Gmail read access sufficient for metadata and message evaluation
- Gmail modify access for label application
- optional label-management scope only if OpenClaw must create labels itself

### Default Data Handling

Persist by default:

- message ID
- thread ID
- sender/domain
- received timestamp
- Gmail labels
- applied `claw-*` labels
- outcome flags such as `reviewed`, `alerted`, `ignored`, `kept`
- sender-level aggregates

Do not persist by default:

- full message body
- attachments
- raw MIME payloads
- long-form generated summaries

### Retention

- message-level metadata retention: 30 days
- sender-level aggregate retention: 6 months
- persisted message body retention: none by default

### LLM Use

The LLM should not process every email.

Preferred order:

1. Gmail event arrives
2. deterministic code fetches metadata first
3. deterministic rules decide whether to ignore, alert directly, or request richer classification
4. only selected messages reach the LLM

LLM input should be minimal:

- subject
- sender/from
- snippet or short extracted plain text
- small cleaned excerpt when needed

## Integration Options Considered

### Option A: Gmail API Push via Pub/Sub Push Subscription

Shape:

- Gmail publishes mailbox change notifications to a Pub/Sub topic
- Pub/Sub pushes notifications to a public HTTPS webhook owned by OpenClaw

Pros:

- near-real-time delivery
- event-driven architecture
- minimal polling behavior

Cons:

- requires a public internet-reachable HTTPS endpoint
- adds endpoint hardening and webhook verification concerns
- does not fit Olaf's current network posture

Verdict:

- not selected for current deployment
- may become viable later if Olaf is intentionally exposed or fronted by a secure public ingress

### Option B: Gmail API Push via Pub/Sub Pull Subscription

Shape:

- Gmail publishes mailbox change notifications to a Pub/Sub topic
- OpenClaw runs a worker that pulls notifications from a Pub/Sub subscription over outbound HTTPS

Pros:

- near-real-time enough for V1
- no public inbound endpoint required
- stays aligned with Gmail-native labels, history IDs, and mailbox semantics
- fits Olaf's current "not internet-reachable" constraint

Cons:

- still requires a Google Cloud project and Pub/Sub resources
- requires a long-running worker or scheduled pull loop
- Gmail watch renewals still need to be maintained

Verdict:

- selected default architecture for V1

### Option C: Gmail API Polling

Shape:

- OpenClaw periodically polls Gmail API endpoints such as mailbox history or message metadata

Pros:

- no Pub/Sub or inbound endpoint required
- simpler cloud footprint
- still uses Gmail-native labels and mailbox semantics

Cons:

- not truly push-driven
- more API churn and bookkeeping
- more delay between message arrival and processing

Verdict:

- acceptable fallback if Pub/Sub setup proves too annoying
- not preferred if near-real-time behavior remains a goal

### Option D: Gmail via IMAP

Shape:

- OpenClaw connects to Gmail over IMAP and watches for mailbox changes using IMAP semantics

Pros:

- avoids Pub/Sub
- workable for message detection and fetch

Cons:

- labels do not map cleanly to Gmail's native label model
- multi-label workflows become awkward
- Gmail API would likely still be needed for label writes

Verdict:

- rejected for V1 because labels are central to the workflow

## Chosen Integration Approach

For V1, the preferred path is:

- Gmail watch
- Google Cloud Pub/Sub topic
- Pub/Sub pull subscription
- OpenClaw outbound pull worker
- Gmail API fetch and label writes

Reasoning:

- preserves Gmail-native behavior
- avoids public internet exposure for Olaf
- keeps the architecture event-driven without requiring a public webhook
- is a better fit than IMAP when additive Gmail labels are a core feature

## High-Level Architecture

### 1. Secret and Environment Layer

Purpose:

- provide stable, secure runtime configuration

Inputs:

- 1Password-managed secrets
- `systemd` service environment

Outputs:

- Gmail OAuth credentials
- Pub/Sub credentials/config
- optional webhook secret values if a future push endpoint is ever enabled

### 2. Gmail Event Intake

Purpose:

- receive mailbox change notifications

Inputs:

- Gmail watch registration
- Google Pub/Sub topic
- Pub/Sub pull subscription

Outputs:

- mailbox history/change events

Rules:

- treat events as triggers, not full message payloads
- record history checkpoints for replay and dedupe
- default to pull delivery because Olaf is not internet-reachable
- treat Pub/Sub push/webhook delivery as an optional future variant, not the default

### 3. Consumer and Dedupe Layer

Purpose:

- normalize and safely process incoming events

Responsibilities:

- verify event authenticity
- decode event payload
- compare history IDs / checkpoints
- dedupe repeated notifications
- request message metadata for newly relevant messages
- acknowledge pulled Pub/Sub messages only after safe processing

### 4. Metadata and Optional Content Fetch

Purpose:

- fetch only the minimum Gmail data required for classification

Default:

- metadata first

Optional:

- limited content fetch only when deterministic rules or classification policy require it

### 5. Classification Layer

Purpose:

- propose `claw-*` labels conservatively

Modes:

- deterministic-only classification
- deterministic plus optional LLM classification

### 6. Label and Alert Layer

Purpose:

- apply approved Gmail labels and trigger alerts when warranted

Responsibilities:

- dry-run label proposals
- live Gmail label writes when enabled
- alert generation for `claw-alert`
- threshold-based queue or sender escalation

### 7. Aggregate and Retention Layer

Purpose:

- maintain sender-level behavior summaries while pruning message-level metadata on schedule

Responsibilities:

- sender recurrence tracking
- outcome rollups
- unsubscribe candidate accumulation
- metadata pruning jobs

## Labeling Policy

### `claw-action`

Meaning:

- requires meaningful attention
- time-sensitive, consequential if ignored, or clearly needs a decision, reply, or task

### `claw-alert`

Meaning:

- escalation signal
- can apply to a single message or to a queue/pattern threshold

Examples:

- urgent `claw-action`
- ambiguous but time-sensitive `claw-review`
- excessive `claw-unsub` accumulation indicating cleanup attention is needed

### `claw-review`

Meaning:

- worth reading, disambiguating, or checking later
- use when confidence is mixed or when the system should avoid overcommitting

### `claw-unsub`

Meaning:

- candidate for unsubscribe, suppression, or later sender-level cleanup
- intended to feed noise-reduction workflows, not just decorative classification

### Coexistence Rules

- labels are additive
- `claw-review` may coexist with any other label
- `claw-alert` is an escalation overlay, not a semantic subtype
- `claw-unsub` should rarely coexist with `claw-action` unless there is clear contradiction and human review is needed

## `claw-unsub` Evaluation

### Message-Level Signals

- obvious marketing or newsletter language
- `List-Unsubscribe` header present
- mailing-list or campaign sender pattern
- promo-style subject repetition
- footer phrases like:
  - unsubscribe
  - manage preferences
  - view in browser
- not from an allowlisted sender or domain

### Sender-Level Signals

- repeated sends from the same sender or stream
- repeated low-value outcomes over time
- repeated prior `claw-unsub` or related review outcomes
- absence of meaningful action-oriented outcomes from the sender

### V1 Conservative Rule

Auto-apply `claw-unsub` only when both are true:

- strong newsletter/promotional evidence
- recurring low-value pattern from the sender or stream

Otherwise:

- use `claw-review`

## State and Storage Design

### Message-Level Metadata Record

Suggested fields:

- `message_id`
- `thread_id`
- `sender`
- `sender_domain`
- `received_at`
- `gmail_labels`
- `claw_labels`
- `outcome_flags`
- `history_id`
- `processed_at`

### Sender-Level Aggregate Record

Suggested fields:

- `sender_key`
- `seen_count`
- `review_count`
- `action_count`
- `alert_count`
- `unsub_count`
- `last_seen_at`
- `last_outcome_at`

### Idempotency

- event processing must be safe to replay
- repeated Pub/Sub deliveries must not duplicate writes or alerts
- history checkpoints should make event progression auditable

## Observability and Safety

Required:

- structured logs for event receipt and processing decisions
- audit log for label proposals and writes
- metrics for:
  - events received
  - messages fetched
  - labels proposed
  - labels written
  - alerts emitted
  - errors and retries
- dead-letter handling for failed event processing
- manual disable switch for:
  - classification
  - Gmail writes
  - alerts

Credential safety requirements:

- startup should fail loudly if required secrets are missing
- secret presence should be validated without logging secret values
- no fallback to stale plaintext local credentials once 1Password migration is complete

## Phased Implementation Plan

### Phase 0: Prerequisites, Design, and Consent

Scope:

- finalize design
- finalize OAuth scope posture
- finalize retention and privacy posture
- migrate external credentials into 1Password-backed runtime env
- validate 1Password-backed service environment setup

Validation:

- inventory confirms no external credentials remain stored directly in OpenClaw-managed config or local plaintext secret files
- service starts with required Gmail/Pub/Sub credentials available
- restart behavior is reliable
- privacy and retention decisions are explicitly approved

Manual setup/approval required:

- credential inventory and migration review
- 1Password secret retrieval setup
- `systemd` environment injection validation
- OAuth scope approval
- label set approval
- retention approval

### Phase 1: Gmail Watch and Pub/Sub Plumbing

Scope:

- register Gmail watch
- create Pub/Sub topic and pull subscription
- receive raw mailbox events only

Validation:

- Gmail events arrive reliably
- history IDs are tracked correctly
- replay and dedupe logic is understood
- pull worker behaves correctly without public ingress

Manual setup/approval required:

- Google Cloud project configuration
- Pub/Sub resource creation
- Gmail watch registration
- OAuth consent flow completion
- confirm outbound connectivity from Olaf to Pub/Sub APIs

### Phase 2: Metadata Ingestion and Persistence

Scope:

- fetch metadata only
- store message-level bookkeeping
- maintain sender aggregates
- no LLM and no Gmail label writes yet

Validation:

- metadata schema works
- 30-day message retention works
- 6-month sender aggregate retention works
- sender rollups update correctly

Manual validation required:

- review stored fields against privacy expectations

### Phase 3: Read-Only Classification

Scope:

- run deterministic rules
- optionally run limited LLM classification
- produce proposed labels in dry-run mode

Validation:

- sample proposed labels for precision and usefulness
- inspect false positives and false negatives
- verify minimal LLM input posture

Manual validation required:

- inspect proposed label quality
- approve whether LLM classification remains enabled

### Phase 4: Gmail Label Writes

Scope:

- apply approved `claw-*` labels in Gmail
- remain conservative on `claw-unsub`

Validation:

- labels appear correctly in Gmail
- writes are idempotent
- no bad label churn or over-labeling

Manual setup/approval required:

- enable live write path
- confirm whether labels are pre-created manually or created by code

### Phase 5: Alerting and Escalation

Scope:

- emit alerts for `claw-alert`
- support threshold-based escalation for review or unsubscribe queues

Validation:

- alerts are useful and not noisy
- escalation thresholds are sensible

Manual validation required:

- tune threshold and routing behavior

### Phase 6: Noise-Reduction Workflow

Scope:

- aggregate `claw-unsub` senders
- produce review digest
- optionally recommend suppression or unsubscribe actions

Validation:

- sender-level digests are useful
- actual noise reduction is measurable

Manual approval required:

- any unsubscribe action
- any Gmail filter/mute/suppression action

## Manual Setup and Approval Checklist

- external credential inventory completed
- external credentials migrated into 1Password-backed runtime env
- 1Password secret retrieval works for service startup
- `systemd` service environment injection is validated
- Gmail OAuth scopes approved
- Google Cloud Pub/Sub resources created
- Pub/Sub pull subscription created
- Gmail watch registered
- `claw-*` labels approved
- message metadata retention approved
- sender aggregate retention approved
- LLM classification enabled or disabled explicitly
- Gmail writes enabled only after dry-run review
- unsubscribe or suppression actions remain manual in V1

## Recommended Initial Build Order

1. inventory existing external credentials and migrate them into 1Password-backed runtime env
2. fix secret retrieval and service env injection
3. complete design and consent
4. stand up Gmail watch and Pub/Sub plumbing
5. implement metadata-only ingestion
6. add dry-run classification
7. enable live label writes
8. add alerts
9. add unsubscribe review workflow

## Open Questions

- Should OpenClaw create Gmail labels automatically or should labels be created manually first?
- Should read/unread state be used in V1, or deferred for a stricter privacy posture?
- Should LLM classification be enabled in Phase 3 from day one, or only after deterministic rules are reviewed?
- Should queue-level `claw-alert` thresholds be global or sender-class specific?
- What exact operator workflow should be used for unsubscribe review and approval?
