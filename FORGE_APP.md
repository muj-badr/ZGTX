# Forge App

This repository is a first-class Forge App.

- app_id: `zgtx`
- name: **Forge ZGTX**
- lifecycle: experimental
- Forge contract: `0.2`
- current app version: `0.1.0`
- canonical repository: `muj-badr/Forge-ZGTX`
- canonical constitution: `muj-badr/The-Forge`
- canonical public surface: not assigned; `/zgtx` is reserved and nothing is deployed

Before architecture, identity, integration, or major UI changes:

1. read this repository's `AGENTS.md`;
2. read `muj-badr/The-Forge/AGENTS.md`;
3. read the current Forge Constitution;
4. read the Forge Contracts index and applicable contracts;
5. read the canonical App Registry entry for `zgtx` when it exists;
6. read `docs/development/ACTIVE_CAMPAIGN.md` when present;
7. preserve explicit owner-approved locks and decisions.

## Product

Forge ZGTX is the ZigguratX company/business lane. It is the one Forge App that holds ZigguratX company and business state: company state, ZigguratX-only projects and initiatives, ZigguratX company opportunities, ZigguratX vision and strategy memory, and a read-only projection of zigguratx.ca website status.

ZGTX is not a general-purpose Forge dashboard. It does not do personal growth, habit formation, personal job hunting, personal side-hustle management, household, media, or lifestyle work. Those belong to their owning Forge Apps.

v0.1 navigation is exactly `Overview | Projects | Opportunities | Vision | Website`.

## Authority

ZGTX owns its company-domain records and derived company state: company state, projects, opportunities, and vision.

HAL remains authoritative for zigguratx.ca website monitoring and status. ZGTX consumes HAL data as a read-only projection and MUST NOT create probes, schedulers, uptime polling, or a second source of website-health truth. A missing HAL signal must render as truthful unavailable/degraded state, never as fabricated healthy status.

Concretely, in this repository:

- the Website lane reads HAL through one adapter seam in `src/hal-website-status.js` and renders through `src/website-lane.js`;
- the seam reads the configured HAL endpoint once per explicit user action, and optionally accepts a pushed `hal.website.status` Forge Event; it never schedules, repeats, retries on a timer, or runs in the background;
- no website status is written to ZGTX state or any other local store;
- a HAL status ZGTX cannot recognise, an answer for another host, a stale observation, and any transport failure all render as unavailable/unknown with the reason and the HAL provenance;
- no HAL credential is embedded in the client; `VITE_*` values are public at build time, so a protected HAL surface must be fronted by Forge Core or an edge proxy.

VITA remains authoritative for personal 9-to-5 job hunting and personal side-hustles. ZGTX MUST NOT read or write VITA state.

Forge Core remains authoritative for Forge Identity, cross-app authorization, Forge Events/knowledge platform services, and Forge Coins.

## Forge-wide integrity

Do not read or write another Forge App's private database or source implementation. Cross-app access uses declared APIs, Forge Events, bounded Sparky tools, or provider interfaces.

## Runtime

No ZGTX runtime is deployed. The v0.1 direction is the lightest suitable runtime: a small static web UI with only the minimal persistence that company state actually requires.

Repository work does not authorize a host, container, reverse-proxy, registry, or deployment change. Those remain separate operations and are described in `DEPLOYMENT_PLAN.md`.

## Sparky

Sparky is a client/coach of ZigguratX company capabilities, not the owner of company state. ZGTX v0.1 declares no Sparky context or write tools. Sparky MUST NOT read ZGTX storage directly.

## Design

ZGTX targets Forge Design Contract v0.2 for the shipped v0.1 web surface.

Binding identity decisions are recorded in `APP_IDENTITY.md` and are currently `DRAFT` pending owner approval and real surface verification. Design is functionality-first for v0.1; identity and accessibility are still non-waivable.

## Development

The active release source of truth is `docs/development/ACTIVE_CAMPAIGN.md`.

The v0.1.0 source is complete: `Overview | Projects | Opportunities | Vision | Website`, ZGTX-owned company state/projects/opportunities/vision, a read-only HAL website projection, and separately inspectable product version and build/commit identity. The product version is the `version` in `package.json`; the build commit resolves from an explicit `VITE_BUILD_COMMIT`, then the commit actually built, then `GITHUB_SHA`, then the labelled placeholder `source`. ZGTX never displays a guessed commit, and never displays a guessed website status.

Validation is project-native and runs without a browser, a network, or a deployed host: `npm run build` and `npm test`. `tests/v0-1-scope.test.js` asserts the v0.1 scope itself — the five lanes, the durable VITA/HAL boundary, this app's identity and data authority, one product version across manifest and docs, and the absence of any deployment, host, registry, or monitoring artifact in the repository.

Still outstanding by owner decision, not by omission: `APP_IDENTITY.md` remains `DRAFT` with no human review, the real HAL website-status endpoint is not yet known, and no runtime, route, or Forge App Registry entry exists.
