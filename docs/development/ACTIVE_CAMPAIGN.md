# Forge ZGTX — v0.1.0 Company Lane Foundation Campaign

APP: Forge ZGTX
APP_ID: zgtx
REPOSITORY: muj-badr/Forge-ZGTX
CAMPAIGN: zgtx-v01-company-lane-foundation
TARGET: v0.1.0
STATUS: ACTIVE
CURRENT STAGE: C01 — Repository foundation
LAST UPDATED: 2026-09-28

## Goal

Create Forge ZGTX as the dedicated ZigguratX company/business lane inside the Forge ecosystem.

Forge ZGTX is exclusively for ZigguratX company/business work: company state, ZigguratX-only projects, ZigguratX opportunities, strategy/vision, and zigguratx.ca website status surfaced from HAL.

This is a barebones functional v0.1.0 launch. It is not a CRM, accounting system, generic productivity suite, VITA replacement, or broad personal Forge dashboard.

## Open Issue Triage

SWEEP STATUS: COMPLETE
SWEPT AT: 2026-09-28
TARGET RELEASE: v0.1.0

Unassigned issues requiring owner decision:
- none — repository is newly created for this Campaign and has no prior open product issues.

Resolved during this sweep:
- none

## Campaign LIVE Issue

LIVE ISSUE: https://github.com/muj-badr/The-Forge/issues/478
LIVE ISSUE STATE: ACTIVE

Blueprint/control issue: `[FACTORY BLUEPRINT] Forge ZGTX v0.1.0 — Company Lane Foundation`.

## Requirement Ledger

- [ ] R01 — Forge ZGTX is exclusively the ZigguratX company/business lane.
- [ ] R02 — VITA remains owner of personal 9-to-5 job hunting and personal side-hustles.
- [ ] R03 — General Forge personal growth/tracking/productivity responsibilities remain outside ZGTX.
- [ ] R04 — Overview shows concise company state, active projects, ZigguratX opportunities, website health, and current priorities.
- [ ] R05 — Projects lane lists ZigguratX-only projects/initiatives with minimal representation.
- [ ] R06 — Opportunities lane covers ZigguratX-only jobs/gigs/contracts/consulting/grants/programs/partnerships/client leads.
- [ ] R07 — Vision lane stores ZigguratX vision, strategic direction, current bets, target sectors/capabilities, rejected directions, and major strategy changes.
- [ ] R08 — Website lane surfaces zigguratx.ca monitoring/status by consuming HAL data; HAL remains the monitor.
- [ ] R09 — Navigation exposes Overview | Projects | Opportunities | Vision | Website.
- [ ] R10 — v0.1 stays barebones and functional; no CRM, accounting, giant business suite, or unrelated features.
- [ ] R11 — Use a new standalone Forge App repository and current Forge naming/identity/development conventions.
- [ ] R12 — Prefer the lightest suitable runtime for v0.1.
- [ ] R13 — No live deployment, Caddy mutation, registry mutation, or host runtime change in this Campaign.

## Stages

- [>] C01 — Create repository foundation and Forge App contract files.
- [ ] C02 — Build minimal v0.1 app shell and ZGTX-only lanes.
- [ ] C03 — Add HAL website-status consumption seam for zigguratx.ca.
- [ ] C04 — Weave, validate, and publish Factory PR.

Use:
- [ ] pending
- [>] active
- [x] complete
- [!] blocked
- [-] deferred

## Factory Execution Projection

```text
<!-- FORGE_FACTORY_CAMPAIGN_V1
schema_version: 1
campaign_id: zgtx-v01-company-lane-foundation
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
      summary: Create the new standalone Forge App repository foundation for app_id zgtx and product name Forge ZGTX. Add README.md, AGENTS.md, FORGE_APP.md, forge.app.yaml, APP_IDENTITY.md, DEPLOYMENT_PLAN.md, and this active campaign. Use current Forge contracts and preserve the explicit ZGTX/VITA/personal-Forge boundary.
      acceptance:
        - Repository canonical target is muj-badr/Forge-ZGTX.
        - forge.app.yaml uses app_id zgtx and name Forge ZGTX.
        - forge_master callback points to muj-badr/The-Forge current master documents.
        - Docs explicitly exclude VITA, personal jobs, personal side-hustles, and general Forge productivity from ZGTX.
  - id: C02
    title: Build minimal v0.1 ZGTX app shell and data lanes
    executor: ai
    class: M
    depends_on: [C01]
    task:
      summary: Implement the lightest suitable v0.1 app shell with top-level navigation Overview, Projects, Opportunities, Vision, Website. Add minimal ZigguratX-only data representations for company state, projects, opportunities, and vision/strategy memory. Keep the UI barebones and functional. Do not add CRM, accounting, email automation, generic productivity, personal job hunting, personal gigs, or side-hustle functionality.
      acceptance:
        - Navigation exposes Overview, Projects, Opportunities, Vision, Website and no extra v0.1 product lanes.
        - Overview shows company state, active projects, ZigguratX opportunities, website health summary, and priorities.
        - Projects lane is a minimal ZigguratX-only stream/list.
        - Opportunities lane is company-only and copy-guards against VITA/personal entries.
        - Vision supports vision, strategic direction, current bets, target sectors/capabilities, rejected directions, and major strategy changes.
        - Build/commit identity is visibly inspectable separately from product version.
  - id: C03
    title: Add HAL website-status consumption seam
    executor: ai
    class: S
    depends_on: [C02]
    task:
      summary: Implement the Website lane as a read-only HAL website-status consumer for zigguratx.ca. HAL remains the monitor and source of website health truth. If no exact HAL endpoint exists yet, add a configurable adapter seam and truthful unavailable/degraded empty state with provenance copy. Do not create probes, schedulers, uptime polling, duplicate monitoring storage, or fabricated website status.
      acceptance:
        - Website status source is configurable and identified as HAL.
        - Missing HAL signal produces truthful unavailable/degraded UI, not fake green status.
        - No scheduler, probe, uptime monitor, or duplicate monitoring store is added to ZGTX.
  - id: C04
    title: v0.1 weave, validation, and Factory PR
    executor: ai
    class: S
    depends_on: [C02, C03]
    task:
      summary: Run final source validation, reconcile docs and campaign state, and publish the Factory source PR for Forge ZGTX v0.1.0. Keep deployment, Caddy, Forge registry mutation, and runtime host changes out of this Campaign.
      acceptance:
        - Final validation passes.
        - Campaign and repository docs reflect actual v0.1 scope.
        - No out-of-scope VITA, personal, CRM, accounting, monitoring, deployment, or registry work is included.
FORGE_FACTORY_CAMPAIGN_V1 -->
```

## Current Work

STAGE: C01
GOAL: Establish the independent Forge-ZGTX source foundation through Factory.
BRANCH: pending Factory
PR: pending Factory

ACCEPTANCE:
- Forge App repository conventions are followed.
- ZGTX/VITA/personal-Forge boundaries are explicit and durable.

## Owner Decisions

- Forge ZGTX is a new standalone Forge App/repo for the ZigguratX company/business lane.
- ZGTX must not absorb or duplicate VITA or general personal Forge responsibilities.
- HAL remains authoritative for zigguratx.ca monitoring/status; ZGTX consumes HAL data only.
- v0.1 must stay intentionally barebones and functional.

## Guidance Conflicts / Document Updates

- none identified. Current Forge federation guidance supports a new standalone app repository.

## Deployment Plan Impact

DEPLOYMENT PLAN REVIEW: NEEDED

- components/runtime/build/update/host changes: initial deployable app source to be defined.
- `DEPLOYMENT_PLAN.md` update: required as part of C01 before v0.1 launch.
- No live deployment in this Campaign.

## Blockers

- none

## Deferred / Superseded

- Forge registry membership update deferred until source is proven or explicitly scheduled.
- Live deployment/Caddy/Forge ID cutover deferred.
- CRM, accounting, email automation, and broad business-suite features rejected for v0.1.

## Completed PRs / Evidence

- Blueprint/control issue: https://github.com/muj-badr/The-Forge/issues/478

## Next

Submit this Campaign to Forge Factory intake and let Factory manufacture the v0.1 source PR.

## Closeout

RELEASE: v0.1.0 pending
FINAL PR / RELEASE: pending
KNOWN ISSUES: none yet
DEFERRED TO NEXT CAMPAIGN: deployment/registry if needed after source proof
