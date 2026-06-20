---
type: Playbook
title: Gmail Pub/Sub Design
description: Phased Gmail intake and labeling system with privacy-tight defaults and conservative write behavior.
tags:
  - gmail
  - pubsub
  - openclaw
  - labeling
timestamp: 2026-06-18T00:12:50Z
---

# Purpose

Design a phased Gmail Pub/Sub intake and labeling system for OpenClaw that:

- receives near-real-time Gmail change notifications
- processes email with a privacy-tight default posture
- applies additive `claw-*` labels conservatively
- preserves explicit human approval boundaries for risky or noisy actions

This design is for a cautious V1. It is not intended to be a fully autonomous inbox manager.

## Prerequisite

Before Gmail Pub/Sub work begins, OpenClaw needs reliable secret retrieval at service startup.

Current prerequisite:

- all external credentials used by OpenClaw must be migrated into 1Password-backed runtime environment injection
- OpenClaw must not remain a long-term storage location for those credentials

Required outcome:

- OpenClaw starts under `systemd` with the correct environment populated from 1Password-backed secret sources
- restart behavior is predictable
- credentials can be rotated without ad hoc local edits
- OpenClaw configuration, repo files, and ad hoc local env files do not remain a canonical secret source
- OpenClaw acts as a secret consumer only, not a secret store

## Operating Principles

- Privacy first by default
- Deterministic code before LLM use whenever practical
- Additive labels, not forced single-bucket classification
- Human approval before broader write or cleanup actions
- Prefer under-classification over overconfident automation
- No persisted message body storage by default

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

## Integration Options Considered

### Option A: Gmail API Push via Pub/Sub Push Subscription

Not selected for the current deployment because it requires public inbound HTTPS.

### Option B: Gmail API Push via Pub/Sub Pull Subscription

Selected default architecture for V1 because it avoids a public inbound endpoint and fits the current network posture.

## Citations

[1] [OKF SPEC](https://raw.githubusercontent.com/GoogleCloudPlatform/knowledge-catalog/main/okf/SPEC.md)
