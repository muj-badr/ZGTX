# Forge ZGTX — AI Agent Rules

This repository is a Forge App.

## Mandatory master callback

Before substantial work, read the current master Forge documents in `muj-badr/The-Forge`:

1. `AGENTS.md`
2. `docs/constitution/FORGE_CONSTITUTION_v0.2.md`
3. `docs/contracts/README.md`
4. the specific contracts relevant to the task
5. `registry/apps.yaml` and the `zgtx` app entry

Also read this repository's:

- `FORGE_APP.md`
- `forge.app.yaml`
- `APP_IDENTITY.md` when Forge-owned UI is involved
- `DEPLOYMENT_PLAN.md` before proposing any runtime or host change
- `docs/development/ACTIVE_CAMPAIGN.md` when substantial campaign work is active

The master Forge repository is authoritative for Forge-wide rules. This repository may extend those rules for Forge ZGTX but MUST NOT silently redefine them.

## Identity

- Stable technical identity: `app_id: zgtx`
- Human-facing name: **Forge ZGTX**
- Canonical repository: `muj-badr/Forge-ZGTX`

Never change `app_id` merely because the product name changes. Do not introduce the retired `module_id`.

## Product boundary

ZGTX is the ZigguratX company/business lane and nothing else.

**ZGTX owns:**

- ZigguratX company/business state;
- ZigguratX-only projects and initiatives;
- ZigguratX company opportunities: jobs, gigs, contracts, consulting, grants, programs, partnerships, client leads;
- ZigguratX vision, strategic direction, and strategy memory;
- a read-only projection of zigguratx.ca website status sourced from HAL.

**ZGTX MUST NOT own or absorb:**

- VITA personal 9-to-5 job hunting;
- VITA personal side-hustles, personal gigs, or personal leads;
- general Forge personal growth, tracking, productivity, lifestyle, family, or entertainment domains;
- general Forge owner-life responsibility of any kind;
- CRM, accounting, invoicing, email automation, sales forecasting, AI lead scoring;
- website monitoring, probes, schedulers, or uptime polling — HAL owns those.

When a feature is ambiguous, default it out of ZGTX unless it is clearly a ZigguratX company/business concern. Cross-app data access goes through declared APIs, Forge Events, bounded Sparky tools, or provider interfaces — never another Forge App's private database or source.

## Source-change rule

When authorized GitHub tools/runners are available, use a dedicated branch and pull request. Source changes and deployment are separate operations. Do not edit a live host merely to change source.

## Active v0.1 boundary

The owner-approved v0.1 campaign is a barebones functional launch:

1. navigation is exactly `Overview | Projects | Opportunities | Vision | Website`;
2. company state, projects, opportunities, and vision are ZGTX-owned and locally authoritative;
3. website status is consumed from HAL as a read-only projection;
4. product version and build/commit identity are separately inspectable in the user-facing surface.

Do not pull CRM, accounting, invoicing, forecasting, lead scoring, generic productivity, personal job tracking, or a broad personal Forge dashboard into v0.1.

## Deployment restraint

This campaign is source-only. Do not deploy, mutate Caddy, mutate the Forge App Registry, or mutate a runtime host as part of ordinary source work. Those require separate explicit owner authorization and are described in `DEPLOYMENT_PLAN.md`.

Security, stable `forge_user_id` ownership, backend authorization, data authority, and accessibility are non-waivable even in functionality-first work.
