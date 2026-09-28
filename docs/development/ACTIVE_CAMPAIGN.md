# Forge ZGTX — v0.1.0 Company Lane Foundation Development Campaign

APP: Forge ZGTX
APP_ID: zgtx
REPOSITORY: muj-badr/Forge-ZGTX
CAMPAIGN: zgtx-v010
TARGET: v0.1.0 barebones functional launch
STATUS: ACTIVE
CURRENT STAGE: C01 — Repository foundation (artifacts present; Factory PR pending)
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

Control/blueprint issue #478 is the current Factory-facing live issue for this bootstrap campaign until the new app repository creates its own app-local LIVE issue.

## Requirement Ledger

- [x] R01 — Create a new standalone Forge App repository target `muj-badr/Forge-ZGTX` using current Forge naming/identity conventions.
- [x] R02 — Stable app identity is `app_id: zgtx`; product name is **Forge ZGTX**.
- [x] R03 — Classify as a first-class Forge App: recommended `realm: core`, `category: productivity`, `forge_type: forge-app`, `type: native`.
- [x] R04 — Include required Forge App root files: `README.md`, `AGENTS.md`, `FORGE_APP.md`, `forge.app.yaml`, `APP_IDENTITY.md`, `DEPLOYMENT_PLAN.md`.
- [x] R05 — Keep ZGTX exclusively bounded to ZigguratX company/business work; explicitly exclude VITA personal job hunting and personal side-hustles.
- [ ] R06 — Navigation exposes exactly `Overview | Projects | Opportunities | Vision | Website` for v0.1.
- [ ] R07 — Overview shows concise company state, active ZigguratX projects, ZigguratX opportunities, zigguratx.ca website health summary, and current priorities.
- [ ] R08 — Projects lane is a minimal ZigguratX-only projects/initiatives stream/list.
- [ ] R09 — Opportunities lane is ZigguratX-only for company jobs/gigs/contracts/consulting/grants/programs/partnerships/client leads; personal jobs/gigs stay in VITA.
- [ ] R10 — Vision lane durably records ZigguratX vision, strategic direction, current bets, target sectors/capabilities, rejected directions, and major strategy changes.
- [ ] R11 — Website lane consumes HAL data for zigguratx.ca status; HAL remains the monitor and ZGTX must not build duplicate monitoring/probes/schedulers.
- [ ] R12 — Prefer the lightest suitable v0.1 runtime; suggested default is small static/Vite web UI with only minimal persistence if needed.
- [ ] R13 — Keep state/data authority local to ZGTX for company state/projects/opportunities/vision; HAL remains authoritative for website monitoring/status.
- [ ] R14 — No CRM, accounting, invoicing, email automation, sales forecasting, AI lead scoring, giant business suite, generic productivity, or unrelated features.
- [ ] R15 — Product version and build/commit identity are separated and visibly inspectable in the user-facing surface.
- [ ] R16 — Minimal validation/build passes.
- [x] R17 — No live deployment, Caddy mutation, Forge registry mutation, or runtime host mutation in this campaign.

R01-R05 and R17 are satisfied by the C01 repository foundation. The full `FORGE_FACTORY_CAMPAIGN_V1` manifest below is the authoritative Factory packet and is left unmodified by workers.

## Stages

- [>] C01 — Create Forge ZGTX repository foundation (artifacts present; awaiting Factory PR/merge)
- [ ] C02 — Build minimal v0.1 ZGTX app shell and data lanes
- [ ] C03 — Add HAL website-status consumption seam
- [ ] C04 — v0.1 weave, validation, and Factory PR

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

STAGE: C01
GOAL: Create the repository foundation and required Forge App artifacts.
BRANCH: factory/job-483
PR: pending Factory execution

C01 ARTIFACTS PRESENT:
- `README.md` — repository overview, ZGTX ownership, explicit VITA/general-Forge/HAL exclusions, layout table.
- `AGENTS.md` — mandatory master Forge callback, identity locks, product boundary, source-change rule, deployment restraint.
- `FORGE_APP.md` — first-class Forge App declaration, authority map, product scope, design and runtime posture.
- `forge.app.yaml` — `app_id: zgtx`, name `Forge ZGTX`, `forge_contract: "0.2"`, `realm: core`, `category: productivity`, `forge_type: forge-app`, `type: native`, canonical `muj-badr/Forge-ZGTX`, `forge_master` callback to `muj-badr/The-Forge`, data authority map, `expose_version`/`expose_commit`.
- `APP_IDENTITY.md` — Design Contract v0.2 identity record, status DRAFT, locked five-lane grammar, non-waivable accessibility.
- `DEPLOYMENT_PLAN.md` — source-only plan; nothing deployed; phased owner-authorized deployment path.
- `docs/development/ACTIVE_CAMPAIGN.md` — this campaign, kept current.

NO IMPLEMENTATION: C01 is documentation and identity only. No `package.json`, app shell, or runtime exists yet by design; those belong to C02.

ACCEPTANCE:
- Factory accepts the campaign.
- Factory jobs stay inside ZigguratX company/business scope.
- No implementation is done manually outside the Factory campaign.

## Owner Decisions

- Forge ZGTX is the dedicated ZigguratX company/business lane.
- VITA remains responsible for personal 9-to-5 job hunting and personal side-hustles.
- General Forge remains responsible for personal growth/tracking/productivity/life domains.
- v0.1 navigation is exactly Overview, Projects, Opportunities, Vision, Website.
- HAL remains authoritative for zigguratx.ca monitoring/status; ZGTX only consumes HAL data/projection.
- No live deployment, Caddy, Forge registry mutation, or runtime host mutation in this source campaign.

## Guidance Conflicts / Document Updates

- none

## Deployment Plan Impact

DEPLOYMENT PLAN REVIEW: DONE

- components/runtime/build/update/host changes: source-only plan; no live deployment in this campaign.
- `DEPLOYMENT_PLAN.md`: created by C01 with a phased, owner-authorized path, ZGTX/HAL/Forge Core/VITA data-authority table, and no baked secrets.
- Nothing in C01 authorizes a host, container, Caddy, registry, or deployment change.

## Blockers

- none at blueprint creation.

## Deferred / Superseded

- Forge Registry entry is deferred until source is proven or separately approved.
- Live deployment, Caddy routing, Forge ID cutover, and host runtime mutation are deferred.
- CRM, accounting, invoicing, email automation, sales forecasting, AI lead scoring, and generic productivity are explicitly out of scope.

## Completed PRs / Evidence

- Blueprint/control issue: https://github.com/muj-badr/The-Forge/issues/478
- Factory job C01: https://github.com/muj-badr/The-Forge/issues/483
- C01 local evidence: required Forge App artifacts present at repository root, `app_id: zgtx` and name `Forge ZGTX` declared in `forge.app.yaml`, and boundary text present in `README.md`, `AGENTS.md`, `FORGE_APP.md`, and this campaign.

## Next

C01 is complete in the working tree. Factory runs final declared validation and publishes the source change.

Then C02: build the minimal v0.1 app shell with exactly `Overview | Projects | Opportunities | Vision | Website`, ZGTX-owned company/projects/opportunities/vision data, and separately inspectable version and build identity.
