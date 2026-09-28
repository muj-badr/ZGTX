# Forge ZGTX — v0.1.0 Company Lane Foundation Development Campaign

APP: Forge ZGTX
APP_ID: zgtx
REPOSITORY: muj-badr/Forge-ZGTX
CAMPAIGN: zgtx-v010
TARGET: v0.1.0 barebones functional launch
STATUS: SOURCE COMPLETE — v0.1.0 source validated; deployment, registry, and host work remain deferred pending owner authorization
CURRENT STAGE: C04 — v0.1 weave, validation, and Factory PR (complete in working tree)
LAST UPDATED: 2026-09-28

## Goal

Create **Forge ZGTX** as the dedicated ZigguratX company/business lane inside the Forge ecosystem.

Forge ZGTX is exclusively for ZigguratX business/company work: company state, ZigguratX-only projects, ZigguratX opportunities, strategy/vision, and zigguratx.ca website status surfaced from HAL.

This is a barebones functional v0.1.0 launch, not a CRM, accounting system, sales suite, generic productivity app, VITA replacement, or broad personal Forge dashboard.

## Product Boundary

- **ZGTX owns:** ZigguratX company/business lane only.
- **VITA owns:** personal 9-to-5 job hunting and personal side-hustles.
- **General Forge ecosystem owns:** personal growth, tracking, productivity, lifestyle, family, entertainment, and other owner-life domains.
- **ZGTX MUST NOT absorb or duplicate:** VITA workflows, personal gigs/jobs, general task/productivity tracking, personal side-hustle management, or generic Forge responsibilities.

If a future feature is ambiguous, default it out of ZGTX unless it is clearly a ZigguratX company/business concern.

The same boundary is durable in `README.md`, `AGENTS.md`, and `FORGE_APP.md`. Later stages MUST NOT weaken it.

## Open Issue Triage

SWEEP STATUS: COMPLETE
SWEPT AT: 2026-09-28
TARGET RELEASE: v0.1.0

Unassigned issues requiring owner decision:
- none; new repository had no prior issues at blueprint creation.

Resolved during this sweep:
- none

## Campaign LIVE Issue

LIVE ISSUE: https://github.com/muj-badr/The-Forge/issues/478
LIVE ISSUE STATE: ACTIVE

Control/blueprint issue #478 is the campaign blueprint. This repository now carries its own Factory PR history: C03 merged as PR #3, and the C02 shell is in that same lineage. The Factory runner publishes the C04 source PR; its number is assigned at publication.

## Requirement Ledger

- [x] R01 — Create a new standalone Forge App repository target `muj-badr/Forge-ZGTX` using current Forge naming/identity conventions.
- [x] R02 — Stable app identity is `app_id: zgtx`; product name is **Forge ZGTX**.
- [x] R03 — Classify as a first-class Forge App: recommended `realm: core`, `category: productivity`, `forge_type: forge-app`, `type: native`.
- [x] R04 — Include required Forge App root files: `README.md`, `AGENTS.md`, `FORGE_APP.md`, `forge.app.yaml`, `APP_IDENTITY.md`, `DEPLOYMENT_PLAN.md`.
- [x] R05 — Keep ZGTX exclusively bounded to ZigguratX company/business work; explicitly exclude VITA personal job hunting and personal side-hustles.
- [x] R06 — Navigation exposes exactly `Overview | Projects | Opportunities | Vision | Website` for v0.1.
- [x] R07 — Overview shows concise company state, active ZigguratX projects, ZigguratX opportunities, zigguratx.ca website health summary, and current priorities.
- [x] R08 — Projects lane is a minimal ZigguratX-only projects/initiatives stream/list.
- [x] R09 — Opportunities lane is ZigguratX-only for company jobs/gigs/contracts/consulting/grants/programs/partnerships/client leads; personal jobs/gigs stay in VITA.
- [x] R10 — Vision lane durably records ZigguratX vision, strategic direction, current bets, target sectors/capabilities, rejected directions, and major strategy changes.
- [x] R11 — Website lane consumes HAL data for zigguratx.ca status; HAL remains the monitor and ZGTX must not build duplicate monitoring/probes/schedulers.
- [x] R12 — Prefer the lightest suitable v0.1 runtime; suggested default is small static/Vite web UI with only minimal persistence if needed.
- [x] R13 — Keep state/data authority local to ZGTX for company state/projects/opportunities/vision; HAL remains authoritative for website monitoring/status.
- [x] R14 — No CRM, accounting, invoicing, email automation, sales forecasting, AI lead scoring, giant business suite, generic productivity, or unrelated features.
- [x] R15 — Product version and build/commit identity are separated and visibly inspectable in the user-facing surface.
- [x] R16 — Minimal validation/build passes.
- [x] R17 — No live deployment, Caddy mutation, Forge registry mutation, or runtime host mutation in this campaign.

R01-R05 and R17 are satisfied by the C01 repository foundation. R06-R10 are satisfied by C02, which also made product version and build/commit identity separately inspectable (R15). C04 completed R15 by injecting a real package version and real commit into the built surface instead of a hardcoded placeholder, with a labelled fallback when no build identity exists. R11 and R13 are satisfied by C03. R12 is satisfied by the C02 Vite static web runtime. R16 is satisfied by `npm run build` and `npm test` passing in the working tree. R14 is enforced by `tests/v0-1-scope.test.js`, which fails if out-of-scope CRM, accounting, invoicing, forecasting, lead-scoring, email-automation, or personal/VITA vocabulary leaves boundary copy, or if a deployment, host, or registry artifact appears in the repository. The full `FORGE_FACTORY_CAMPAIGN_V1` manifest below is the authoritative Factory packet and is left unmodified by workers.

## Stages

- [x] C01 — Create Forge ZGTX repository foundation
- [x] C02 — Build minimal v0.1 ZGTX app shell and data lanes
- [x] C03 — Add HAL website-status consumption seam
- [x] C04 — v0.1 weave, validation, and Factory PR

Use:
- [ ] pending
- [>] active
- [x] complete
- [!] blocked
- [-] deferred

## Factory Execution Projection

<!-- FORGE_FACTORY_CAMPAIGN_V1
schema_version: 1
campaign_id: zgtx-v010
app_id: zgtx
repository: muj-badr/Forge-ZGTX
priority: normal
final_validation:
  commands:
    - [npm, run, build]
jobs:
  - id: C01
    title: Create Forge ZGTX repository foundation
    executor: ai
    class: M
    task:
      summary: |-
        Create the standalone Forge-ZGTX repository foundation for app_id zgtx and product name Forge ZGTX. Add required Forge App repository files: README.md, AGENTS.md with master callback, FORGE_APP.md, forge.app.yaml, APP_IDENTITY.md, DEPLOYMENT_PLAN.md, and keep docs/development/ACTIVE_CAMPAIGN.md current. Use current Forge contracts and preserve the explicit boundary: ZGTX is ZigguratX company/business only; VITA keeps personal job hunting and personal side-hustles; general personal Forge responsibilities stay outside ZGTX. Do not implement unrelated apps or modify live deployment.
      acceptance:
        - Repository canonical target is muj-badr/Forge-ZGTX.
        - forge.app.yaml uses app_id zgtx and name Forge ZGTX.
        - forge_master callback points to muj-badr/The-Forge current master documents.
        - Docs explicitly exclude VITA, personal jobs, personal side-hustles, and general Forge productivity from ZGTX.
        - Required Forge App repository artifacts and active campaign exist.
      files:
        - README.md
        - AGENTS.md
        - FORGE_APP.md
        - forge.app.yaml
        - APP_IDENTITY.md
        - DEPLOYMENT_PLAN.md
        - docs/development/ACTIVE_CAMPAIGN.md
      pr_title: Forge ZGTX v0.1 C01 — repository foundation
      commit_message: "factory: add Forge ZGTX repository foundation"
    validation:
      commands:
        - [test, -f, forge.app.yaml]
        - [test, -f, FORGE_APP.md]
        - [test, -f, AGENTS.md]
        - [test, -f, APP_IDENTITY.md]
        - [test, -f, DEPLOYMENT_PLAN.md]
        - [test, -f, docs/development/ACTIVE_CAMPAIGN.md]
  - id: C02
    title: Build minimal v0.1 ZGTX app shell and data lanes
    executor: ai
    class: M
    depends_on: [C01]
    task:
      summary: |-
        Implement the lightest suitable v0.1 app shell with exactly these top-level navigation lanes: Overview, Projects, Opportunities, Vision, Website. Add minimal ZigguratX-only data representations for company state, projects, opportunities, and vision/strategy memory. Keep the UI barebones and functional. Do not add CRM, accounting, email automation, generic productivity, personal job hunting, personal gigs, or side-hustle functionality.
      acceptance:
        - Navigation exposes Overview, Projects, Opportunities, Vision, Website and no extra v0.1 product lanes.
        - Overview shows company state, active projects, ZigguratX opportunities, website health summary, and priorities.
        - Projects lane is a minimal ZigguratX-only stream/list.
        - Opportunities lane is company-only and copy/model clearly excludes personal jobs/gigs/side-hustles.
        - Vision supports vision, strategic direction, current bets, target sectors/capabilities, rejected directions, and major strategy changes.
        - Build/commit identity is visibly inspectable separately from product version.
      files:
        - src
        - web
        - app
        - package.json
        - tests
        - README.md
        - FORGE_APP.md
        - docs/development/ACTIVE_CAMPAIGN.md
      pr_title: Forge ZGTX v0.1 C02 — app shell and company lanes
      commit_message: "factory: build Forge ZGTX v0.1 app shell"
    validation:
      commands:
        - [npm, install]
        - [npm, run, build]
  - id: C03
    title: Add HAL website-status consumption seam
    executor: ai
    class: S
    depends_on: [C02]
    task:
      summary: |-
        Implement the Website lane as a read-only HAL website-status consumer for zigguratx.ca. HAL remains the monitor and source of website health truth. If no exact HAL endpoint exists yet, add a configurable adapter seam and truthful unavailable/degraded empty state with provenance copy. Do not create probes, schedulers, uptime polling, duplicate monitoring storage, or fabricated website status.
      acceptance:
        - Website status source is configurable and identified as HAL.
        - Missing HAL signal produces truthful unavailable/degraded UI, not fake green status.
        - HAL authority/provenance is visible.
        - No scheduler, probe, uptime monitor, or duplicate website-health truth is added to ZGTX.
      files:
        - src
        - web
        - app
        - tests
        - .env.example
        - docs/development/ACTIVE_CAMPAIGN.md
      pr_title: Forge ZGTX v0.1 C03 — HAL website status seam
      commit_message: "factory: add HAL website status seam"
    validation:
      commands:
        - [npm, run, build]
  - id: C04
    title: v0.1 weave, validation, and Factory PR
    executor: ai
    class: S
    depends_on: [C02, C03]
    task:
      summary: |-
        Run final source validation, reconcile docs and campaign state, and publish the Factory source PR for Forge ZGTX v0.1.0. Keep deployment, Caddy, Forge registry mutation, and runtime host changes out of this campaign unless a later explicit owner instruction adds them.
      acceptance:
        - All acceptance criteria from this campaign are represented in docs/campaign or implemented source.
        - Final validation passes.
        - No out-of-scope VITA, personal, CRM, accounting, monitoring, deployment, Caddy, registry, or runtime-host work is included.
        - docs/development/ACTIVE_CAMPAIGN.md records current status and evidence.
      files:
        - README.md
        - FORGE_APP.md
        - DEPLOYMENT_PLAN.md
        - docs/development/ACTIVE_CAMPAIGN.md
        - src
        - web
        - tests
      pr_title: Forge ZGTX v0.1 C04 — final validation and campaign reconcile
      commit_message: "factory: validate Forge ZGTX v0.1 campaign"
    validation:
      commands:
        - [npm, run, build]
FORGE_FACTORY_CAMPAIGN_V1 -->

## Current Work

STAGE: C04
GOAL: Weave v0.1, run final source validation, reconcile docs and campaign state, and publish the Factory source PR.
BRANCH: factory/job-515
PR: pending Factory execution

C04 WEAVE PRESENT:
- `scripts/build-identity.mjs` — one resolver for the two identity values. Product version comes from `package.json`; build commit resolves `VITE_BUILD_COMMIT` → `BUILD_COMMIT` → the commit actually built (`git rev-parse --short HEAD`) → `GITHUB_SHA` for a git-less build → the labelled placeholder `source`. It never invents a commit.
- `vite.config.js` — injects `VITE_APP_VERSION` and `VITE_BUILD_COMMIT` at build and dev time. No plugins, no proxy, no server, no deployment behaviour.
- `src/env.js` / `src/main.js` — product version and build commit are read through the one guarded env accessor; the shell no longer hardcodes a version literal, and the topbar and footer still show the two values separately.
- `tests/v0-1-scope.test.js` — final campaign-scope validation: the five-lane navigation constant, required Forge App artifacts, the durable VITA/HAL/navigation boundary in `README.md`/`AGENTS.md`/`FORGE_APP.md`, `app_id: zgtx` identity and ZGTX/HAL data authority in `forge.app.yaml`, one product version across `package.json`/`forge.app.yaml`/`src/env.js`/docs, no deployment, host, registry, or monitoring artifact anywhere in the repository, and out-of-scope CRM/accounting/invoicing/forecasting/lead-scoring/email-automation/personal vocabulary appearing only inside explicit boundary copy.
- `tests/build-identity.test.js` / `tests/runtime-env.test.js` — executable coverage of the identity resolver and the runtime accessor, including that a repository without git metadata reports `source` rather than a fake commit.
- `.env.example` — the `VITE_BUILD_COMMIT` line is now documented as a build-time injection with a local override, not something an operator must keep in step by hand.
- Docs reconciled: `README.md`, `FORGE_APP.md`, `DEPLOYMENT_PLAN.md`, `APP_IDENTITY.md`, and this campaign now describe the same v0.1 scope, the same validation evidence, and the same "nothing is deployed" posture.

V0.1 SURFACE AS BUILT:
- `Overview` — company state and current priorities, active ZigguratX projects, ZigguratX company opportunities, and the HAL-sourced website-health card.
- `Projects` — ZigguratX-only project/initiative stream.
- `Opportunities` — ZigguratX company opportunities only (contract, consulting, grant, program, partnership, client lead, company job, company gig), with the VITA exclusion stated in the lane.
- `Vision` — durable strategy memory: vision, strategic direction, current bets, target sectors, capabilities, rejected directions, strategy changes.
- `Website` — read-only HAL projection with provenance, plus the explicit statement that ZGTX runs no probe, scheduler, or uptime polling.
- product version and build/commit identity, separately inspectable in the topbar and footer.
- persistence is ZGTX-owned company state only, in browser storage under `forge.zgtx.v0.1`.

TRUTHFULNESS POSTURE:
- unconfigured endpoint, non-http(s) endpoint, no `fetch`, timeout, network failure, non-2xx, unreadable body, an answer with no `zigguratx.ca` entry, and an unrecognised HAL label all render as unavailable/unknown with the reason. No payload shape is promoted to healthy without a recognised HAL label.
- a HAL observation older than the staleness window is shown with its real age and marked not current rather than presented as current health.
- when no HAL endpoint is configured the lane still renders and says so; it never invents a status.
- build identity is honest in the same way: an unidentifiable build says `source` or `dev`, never a guessed commit.

ASSUMED SEAM: the Forge Events browser binding is assumed to be `globalThis.ForgeEvents` or `globalThis.forge.events` exposing `on(topic, handler)`, because no Forge Core browser client contract is fixed. When no event bus is present, the on-demand read is the only path. This is recorded as an assumption, not a contract.

ACCEPTANCE:
- All acceptance criteria from this campaign are represented in this ledger, in repository docs, or in implemented source; the representation is asserted by `tests/v0-1-scope.test.js`.
- Final validation passes: declared `npm run build`, plus `npm test`.
- No out-of-scope VITA, personal, CRM, accounting, monitoring, deployment, Caddy, registry, or runtime-host work is included; the repository contains no deployment, host, registry, or monitoring artifact at all.
- This campaign records current status and evidence.

## Owner Decisions

- Forge ZGTX is the dedicated ZigguratX company/business lane.
- VITA remains responsible for personal 9-to-5 job hunting and personal side-hustles.
- General Forge remains responsible for personal growth/tracking/productivity/life domains.
- v0.1 navigation is exactly Overview, Projects, Opportunities, Vision, Website.
- HAL remains authoritative for zigguratx.ca monitoring/status; ZGTX only consumes HAL data/projection.
- No live deployment, Caddy, Forge registry mutation, or runtime host mutation in this source campaign.
- The exact HAL website-status endpoint is not yet fixed, so C03 ships a configurable seam plus a truthful unavailable state instead of a guessed contract.

## Guidance Conflicts / Document Updates

- none

## Deployment Plan Impact

DEPLOYMENT PLAN REVIEW: DONE

- components/runtime/build/update/host changes: source-only plan; no live deployment in this campaign.
- `DEPLOYMENT_PLAN.md`: created by C01 with a phased, owner-authorized path, ZGTX/HAL/Forge Core/VITA data-authority table, and no baked secrets.
- C03 changes no host, container, Caddy, registry, or runtime configuration. Wiring a real HAL endpoint is a later owner-authorized configuration step and is not a deployment.
- C03 adds a required build-tooling preinstall step so `npm run build` succeeds from a clean checkout; this is a local build convenience, not a runtime change.
- C04 changes no host, container, Caddy, registry, routing, or runtime configuration. `vite.config.js` and `scripts/build-identity.mjs` only decide what version and commit the build stamps into the bundle; they start no server, publish no image, and change no route. `DEPLOYMENT_PLAN.md` is re-read and unchanged in substance: nothing is deployed, and every phase still requires separate owner authorization.

## Blockers

- No exact HAL website-status endpoint is known yet. This did not block the campaign: the seam is configurable and the lane degrades truthfully. Pointing it at the real HAL endpoint is later owner-authorized configuration.
- A Forge Core browser event-bus contract is not yet fixed; the subscription is optional and the on-demand read is the fallback.
- A live host, route, and Forge App Registry entry do not exist. They are not blockers for v0.1 source; they are the first things an owner must authorize after review.

## Deferred / Superseded

- Forge Registry entry is deferred until the owner reviews the completed v0.1 source and separately approves registry mutation.
- Live deployment, Caddy routing, Forge ID cutover, and host runtime mutation are deferred.
- CRM, accounting, invoicing, email automation, sales forecasting, AI lead scoring, and generic productivity are explicitly out of scope.
- Any ZGTX-owned website monitoring, probe, scheduler, uptime history, or status database stays out of scope permanently; HAL owns it.

## Completed PRs / Evidence

- Blueprint/control issue: https://github.com/muj-badr/The-Forge/issues/478
- Factory job C01: https://github.com/muj-badr/The-Forge/issues/483
- Factory job C02: PR merged in this repository — minimal v0.1 app shell and company lanes.
- Factory job C03: PR merged in this repository — HAL website-status consumption seam.
- Factory job C04: this working tree — v0.1 weave, final validation, and campaign reconcile.
- C01 local evidence: required Forge App artifacts present at repository root, `app_id: zgtx` and name `Forge ZGTX` declared in `forge.app.yaml`, and boundary text present in `README.md`, `AGENTS.md`, `FORGE_APP.md`, and this campaign.
- C02 local evidence: `npm run build` produces the five-lane shell; Overview, Projects, Opportunities, Vision, and Website lanes render; product version and build identity are separately inspectable.
- C03 local evidence: `npm test` covered seam normalization, every unavailable/degraded path, stale and unrecognised-signal handling, the absence of scheduler/probe/persistence primitives in `src/`, the lane copy that carries HAL authority and provenance, and a real-DOM boot of the five-lane shell proving the lane never claims healthy without a HAL signal. `npm run build` succeeded from a clean checkout with no `node_modules` present.
- C04 local evidence: declared `npm run build` succeeds and `npm test` passes 72 checks. The new checks prove the five-lane navigation constant, the durable VITA/HAL boundary in the three top-level docs, the `zgtx` identity and ZGTX/HAL data authority in `forge.app.yaml`, one product version across `package.json`, `forge.app.yaml`, `src/env.js`, `README.md`, and `FORGE_APP.md`, a repository with no deployment, host, registry, or monitoring artifact, out-of-scope vocabulary confined to boundary copy, and build identity that resolves honestly (explicit value, then the commit actually built, then a CI commit, then the labelled placeholder `source`). A real `vite build` in this working tree stamps the real short commit into the bundle, so the shipped surface shows an honest build identity instead of a placeholder.
- The manifest block above is unchanged by workers; Factory owns the packet.

## Next

The v0.1.0 source campaign is complete. Factory runs the declared final validation and publishes the source PR; merge follows Forge policy.

What remains is deliberately outside this Blueprint and needs explicit owner instruction:

1. owner review of the v0.1 source and of `APP_IDENTITY.md`, which is still `DRAFT` and has had no human review;
2. owner-authorized configuration of a real HAL website-status endpoint, if one exists;
3. a Forge Core browser event-bus contract, to replace the assumed `ForgeEvents` binding;
4. owner-authorized deployment phases 3-5 in `DEPLOYMENT_PLAN.md`: a runtime, a Forge App Registry entry for `zgtx`, and public routing under the Forge ID boundary.
