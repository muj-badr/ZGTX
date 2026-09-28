# Forge ZGTX

**Forge ZGTX** (`app_id: zgtx`) is the dedicated ZigguratX company/business lane in the Forge ecosystem.

Canonical repository: `muj-badr/Forge-ZGTX` · Forge contract: `0.2` · current version: `0.1.0` · lifecycle: experimental

## What ZGTX is

ZGTX holds ZigguratX company and business work in one place:

- company/business state;
- ZigguratX-only projects and initiatives;
- ZigguratX company opportunities: jobs, gigs, contracts, consulting, grants, programs, partnerships, client leads;
- ZigguratX vision, strategic direction, and strategy memory;
- a read-only projection of zigguratx.ca website status sourced from HAL.

v0.1 navigation is exactly `Overview | Projects | Opportunities | Vision | Website`.

## Boundary

- **ZGTX owns:** the ZigguratX company/business lane only.
- **VITA owns:** personal 9-to-5 job hunting and personal side-hustles, personal gigs, and personal leads.
- **General Forge owns:** personal growth, tracking, productivity, lifestyle, family, entertainment, and other owner-life domains.
- **HAL owns:** zigguratx.ca monitoring — probes, schedulers, uptime polling, and website-health truth. ZGTX only consumes a read-only HAL projection and never builds duplicate monitoring.
- **Forge Core owns:** Forge Identity, cross-app authorization, Forge Events, and Forge Coins.

ZGTX explicitly does not do CRM, accounting, invoicing, email automation, sales forecasting, or AI lead scoring. When a feature is ambiguous, default it out of ZGTX unless it is clearly a ZigguratX company/business concern.

Cross-app data access goes through declared APIs, Forge Events, bounded Sparky tools, or provider interfaces — never another Forge App's private database or source.

## Repository layout

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | AI agent rules and the mandatory master Forge callback |
| `FORGE_APP.md` | first-class Forge App declaration, authority, and product boundary |
| `forge.app.yaml` | machine-readable app identity and contract declaration |
| `APP_IDENTITY.md` | Forge Design Contract v0.2 identity record (DRAFT) |
| `DEPLOYMENT_PLAN.md` | source-only deployment plan; nothing deployed |
| `docs/development/ACTIVE_CAMPAIGN.md` | active v0.1.0 campaign and Factory build packet |

## Status

This repository is the v0.1.0 foundation. The app implementation lands in later campaign stages; `docs/development/ACTIVE_CAMPAIGN.md` is the authoritative build packet. No runtime is deployed and no deployment, Caddy, registry, or host change is in scope for this campaign.

## Contributing

Work on a dedicated branch and open a pull request. Source changes and deployment are separate operations. Read `AGENTS.md` and the master Forge documents in `muj-badr/The-Forge` before substantial work.
