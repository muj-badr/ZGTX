# Forge ZGTX — AI Agent Rules

This repository is a Forge App. Before substantial work read the current master Forge `AGENTS.md`, Constitution, contracts index and relevant contracts, the `zgtx` registry entry, then this repository's `FORGE_APP.md`, `forge.app.yaml`, `APP_IDENTITY.md`, `DEPLOYMENT_PLAN.md`, `docs/design/FRONTIER_APPROVED.md` and active campaign guidance.

## Identity and product

- Stable technical identity: `app_id: zgtx`
- Human-facing name: **Forge ZGTX**
- Canonical repository: `muj-badr/Forge-ZGTX`
- Current product: private scientific R&D and ZigguratX startup execution workbench

ZGTX owns user-scoped research missions and linkage, evidence, notebook records, funding/application tracking, startup AI/cloud credit programme tracking, ZigguratX consulting/service leads, proposals, partnerships and settings. It is not the public zigguratx.ca site, VITA personal employment, MINT unrelated gigs, or a generic personal dashboard.

Forge Core remains authoritative for identity and cross-app authorization. HAL owns website monitoring, VOX owns mail and FLOW owns tasks. Never read another app's private database. Missing integrations render disconnected or unknown.

## Non-waivable rules

- Any backend write must use verified Forge proxy identity and fail closed without it. Never trust a browser-submitted `forge_user_id`.
- Secrets stay server-side. Never place Zotero/provider tokens in `VITE_*` values or UI output.
- Scientific citations and company programme records need visible provenance. Never invent findings, awards, balances, eligibility, deadlines, traffic, mail, tasks or agent activity.
- External submissions are supervised links/actions only; never auto-apply or send without explicit approval.
- Preserve and migrate v0.1 browser-local records where possible.
- HAL remains read-only and on-demand; never add probes, polling, schedulers or duplicate website status.
- Source and deployment are separate. Do not deploy, mutate routing, registry or live hosts without separate authorization.
