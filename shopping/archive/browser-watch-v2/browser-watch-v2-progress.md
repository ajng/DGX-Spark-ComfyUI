# Browser Watch V2 Progress

Status: active planning

## How This File Is Used

- Track phase-by-phase progress so work can pause and resume safely.
- Record actual time spent per phase to improve ETA confidence.
- Record usage snapshots near each checkpoint.
- Give Albert concrete QA smoke tests at each handoff.
- Record human-assisted shortcuts that reduce wasted automation work.

## Usage And Pause Rules

- Every phase checkpoint should record:
  - timestamp
  - current window remaining
  - weekly remaining
  - risk level: low / medium / high
  - recommendation: continue / pause / narrow-slice-only
- If the runtime exposes remaining time but not explicit reset timestamps, estimate the next reset from the checkpoint timestamp plus the reported remaining time.
- Treat estimated resets as approximate, not authoritative.
- If the weekly window does not expose a precise reset timestamp, record only the remaining weekly time and defer exact restart planning until the next fresh snapshot.

### Suggested Pause Thresholds

- Low risk: more than 45m left in the current window.
- Medium risk: 20m to 45m left; continue only for contained tasks.
- High risk: under 20m left; stop after the current checkpoint unless the remaining task is trivial.
- Hard stop recommendation: under 10m left in the current window.

## Phase Ledger

### Phase 0: Spec and environment validation

Status: completed

Completed:
- Identified current watch pain points around bot-gated sources
- Added daily background digest in Albert DM
- Reframed architecture from page checker to stateful offer verification engine
- Confirmed current host is effectively headless-first
- Confirmed node/npm/uv are available
- Confirmed no browser binary is currently installed on PATH
- Confirmed Playwright CLI resolves via npx

Open questions:
- Exact install path for Playwright plus Linux deps
- Whether ZIP/store context is included in the first Best Buy slice
- Which authenticated site should be the first auth proof after Best Buy

Actual time spent:
- Not yet tracked from a formal phase start

Latest usage snapshot:
- 2026-05-30: session window had about 59m remaining; week had about 8h 56m remaining
- Approximate next current-window reset from that snapshot: about 2026-05-30 12:07 UTC

QA smoke tests for Albert:
- Review browser-watch-v2-plan.md for phase boundaries and exit criteria
- Confirm the install philosophy: upstream Playwright first, distro packages only for OS deps/xvfb
- Confirm that Phase 2 should stay narrow

Next checkpoint output must include:
- progress summary
- updated time spent
- updated usage snapshot
- go/pause recommendation

### Phase 1: Browser foundation

Status: completed

Completed:
- Created isolated Node/Playwright workspace at shopping/browser-watch
- Installed Playwright library dependency locally
- Confirmed Playwright bundled Chromium installer does not support ubuntu26.04-x64 on this host
- Downloaded external Chrome for Testing locally and configured Playwright to use it
- Added local unzip shim to avoid a root-only package install for browser extraction
- Captured working smoke-test artifacts:
  - screenshot
  - HTML snapshot
  - trace zip
  - summary JSON
- Confirmed headless browser launch works locally

Manual follow-up still recommended:
- xvfb and xauth are now installed for virtual-headed triage/debug sessions

Actual time spent:
- Approx. 15 minutes for setup, workarounds, and smoke-test validation

Latest usage snapshot:
- 🦞 OpenClaw 2026.5.18 (50a2481)\n⏱️ Uptime: gateway 14h 4m · system 10d\n🧠 Model: openai-codex/gpt-5.4 · 🔑 oauth (openai-codex:albertjng@gmail.com (albertjng@gmail.com))\n🧮 Tokens: 362 in / 196 out\n🗄️ Cache: 100% hit · 119k cached, 0 new\n📚 Context: 119k/272k (44%) · 🧹 Compactions: 0\n📊 Usage: 5h 89% left ⏱4h 55m · Week 44% left ⏱7h 19m\n🧵 Session: agent:main:telegram:default:direct:8683306243 • updated 5m ago\n⚙️ Execution: direct · Runtime: OpenAI Codex · Think: medium · Text: low · elevated\n🪢 Queue: steer (depth 0)

Approximate next current-window reset from latest snapshot:
- infer from the runtime's remaining-window report at checkpoint time

QA smoke tests for Albert:
- Run: `cd /home/albert/.openclaw/workspace/shopping/browser-watch && npm run smoke`
- Verify these files exist:
  - `artifacts/smoke/example.png`
  - `artifacts/smoke/example.html`
  - `artifacts/smoke/trace.zip`
  - `artifacts/smoke/summary.json`
- Open `summary.json` and confirm the title is `Example Domain`

Recommendation:
- Continue to Phase 2 after xvfb planning is acknowledged; xvfb install itself is only needed for future virtual-headed debug runs, not for the next narrow headless Best Buy slice

### Phase 2: Narrow Best Buy prototype

Status: completed

Completed so far:
- Added a narrow Best Buy single-SKU prototype at `shopping/browser-watch/scripts/bestbuy-single.js`
- Chose tracked SKU `6566916` from the Mac local-AI watch as the first probe target
- Confirmed a raw Playwright page-flow approach was hanging or stalling on this host/site combination
- Switched the narrow slice to a browser CLI probe using the same local Chrome-for-Testing binary
- Implemented explicit structured result output with:
  - site
  - sku
  - outcome
  - block markers
  - elapsed time
  - probe stderr previews
  - artifact directory
- Verified the probe now completes instead of hanging
- Current Chrome Best Buy result on this host for the tracked SKU is `blocked` with marker `transport_empty`
- Confirmed via Chrome netlog that this is not a DNS or TLS failure:
  - `www.bestbuy.com` resolves successfully
  - the request is sent to Best Buy/Akamai infrastructure
  - a real Best Buy certificate is presented
- Confirmed via live Chrome CDP probe that the main document request never reaches navigation commit on this host:
  - the request is issued as a normal `GET` document navigation
  - `page.goto(..., waitUntil: "commit")` times out after 15s
  - the page remains on `about:blank` with a temporary loading title
  - the request later collapses into `net::ERR_ABORTED`
- Re-tested with Albert's manually verified direct Best Buy Mac Studio product URL:
  - `https://www.bestbuy.com/product/apple-mac-studio-m4-max-1tb-ssd-silver/JJGCQYGKGW`
  - Playwright launches normally and reaches `page.goto`
  - navigation again times out before `commit`
  - title becomes a temporary `Loading ...` string
  - final URL remains `about:blank`
- Conclusion: the failure is not specific to the older `/site/...skuId=` product-path shape
- Re-tested the same direct Best Buy URL after cleaning up the broken proprietary NVIDIA stack and switching the host to `nouveau`:
  - Playwright launch/context/page creation still succeed
  - navigation still times out before `commit`
  - title is still a temporary `Loading ...` string
  - final URL is still `about:blank`
- Conclusion: the host GPU driver cleanup did not materially change the Best Buy pre-commit failure
- Final decision for this phase:
  - Best Buy is excluded from the local deterministic layer on this host
  - no remote/managed browser path will be pursued for this watch right now
  - future reconsideration requires an explicit strategy change, not more retries
- Learned a process correction for future slices:
  - use Albert-provided, manually verified first-party product URLs when available
  - avoid wasting time on in-flow product discovery for anti-bot retailers unless discovery itself is the thing under test
- Attempted a local Firefox follow-up:
  - direct Firefox CLI headless launch works enough to print its version
  - Firefox CLI screenshot path is unhealthy on this host and reports `RenderCompositorSWGL failed mapping default framebuffer`
  - Playwright Firefox automation exits during launch on this host before navigation, even against `https://example.com`

Limitations observed:
- No HTML body, title, screenshot, or price has been produced yet for the tracked Best Buy SKU on this host
- The Chrome path proves the engine can distinguish an empty retrieval path from a no-deal condition, but it has not verified the product page
- The deeper Chrome instrumentation suggests the failure happens before first response commit, not in our DOM extraction layer
- The same pre-commit failure occurs on a manually verified direct Best Buy product URL
- The same pre-commit failure still occurs after the host GPU driver cleanup
- The Firefox path did not reach a meaningful Best Buy test because the local automation/runtime failed earlier
- The current implementation is a narrow probe, not yet the long-term generalized adapter shape
- Because Best Buy is now excluded locally, these limitations are recorded as rationale rather than an active blocker for the next phase

Actual time spent:
- Approx. 60 minutes total across:
  - the first narrow Best Buy slice
  - Chrome browser CLI fallback and netlog instrumentation
  - failed virtual-headed triage
  - Firefox runtime validation
  - Chrome CDP/event instrumentation

Latest usage snapshot:
- 🦞 OpenClaw 2026.5.18 (50a2481)\n⏱️ Uptime: gateway 19h 12m · system 10d 5h\n🧠 Model: openai-codex/gpt-5.4 · 🔑 oauth (openai-codex:albertjng@gmail.com (albertjng@gmail.com))\n🧮 Tokens: 2.4k in / 357 out\n🗄️ Cache: 99% hit · 158k cached, 0 new\n📚 Context: 160k/272k (59%) · 🧹 Compactions: 0\n📊 Usage: 5h 81% left ⏱4h 49m · Week 37% left ⏱2h 12m\n🧵 Session: agent:main:telegram:default:direct:8683306243 • updated 10m ago\n⚙️ Execution: direct · Runtime: OpenAI Codex · Think: medium · Text: low · elevated\n🪢 Queue: steer (depth 0)

QA smoke tests for Albert:
- Run: `cd /home/albert/.openclaw/workspace/shopping/browser-watch && npm run bestbuy:single`
- Verify `artifacts/bestbuy-single/extracted.json` exists
- Verify the result does not hang indefinitely
- Verify the JSON currently reports:
  - `site: "bestbuy"`
  - `sku: "6566916"`
  - `outcome: "blocked"`
  - `block.markers` includes `transport_empty`
- Optional Firefox validation:
  - Run: `cd /home/albert/.openclaw/workspace/shopping/browser-watch && timeout 15s .browser-cache/firefox/linux-stable_151.0.2/firefox/firefox --headless about:blank`
  - Expect a headless banner plus a compositor warning on stderr; this confirms the host-specific Firefox limitation we hit during automation

Recommendation:
- Phase 2 can close with an explicit exclusion decision for Best Buy in the local deterministic layer
- Move on to the next phase without reopening local Best Buy debugging unless the access strategy changes

### Phase 3: Engine generalization

Status: pending

### Phase 4: Authenticated session proof

Status: pending

### Phase 5: Apple migration and dual-run validation

Status: pending
