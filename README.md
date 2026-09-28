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

## Website status seam (HAL)

The Website lane is a read-only projection of zigguratx.ca health that HAL owns. ZGTX adds no monitoring of its own.

- source of truth: HAL, never ZGTX;
- read model: one user-triggered `GET` of the HAL status endpoint, plus an optional subscription to the `hal.website.status` Forge Events topic when Forge Core exposes an event bus on the page;
- no probe, scheduler, interval, retry loop, uptime poll, or background worker exists anywhere in `src/`;
- no website status is persisted: nothing about zigguratx.ca is written to ZGTX state, and the projection is forgotten on reload;
- no credentials: every `VITE_*` value is compiled into the public bundle, so a protected HAL surface must be exposed through Forge Core or an edge proxy.

Configure the seam with `.env.example`:

| Variable | Meaning |
| --- | --- |
| `VITE_HAL_WEBSITE_STATUS_URL` | absolute http(s) URL of the HAL website-status read endpoint |
| `VITE_HAL_WEBSITE_STATUS_EVENT` | Forge Events topic ZGTX subscribes to (default `hal.website.status`) |
| `VITE_HAL_WEBSITE_STATUS_TIMEOUT_MS` | bounds one on-demand read; not a poll interval |
| `VITE_HAL_WEBSITE_STATUS_STALE_MS` | age after which a HAL observation is shown as not current |

Truthful states only. When the endpoint is unconfigured, unreachable, slow, non-2xx, unreadable, missing the `zigguratx.ca` entry, or reporting a label ZGTX does not recognise, the lane renders unavailable/unknown with the reason and HAL provenance. ZGTX never promotes a missing or unrecognised signal to a healthy status, and a stale HAL observation is shown with its real age instead of as current health.

The Forge Events client binding is an assumed seam (`globalThis.ForgeEvents` or `globalThis.forge.events`, both exposing `on(topic, handler)`) because no Forge Core browser client contract is fixed yet. When no event bus is present, the on-demand read is the only path and nothing is invented.

## Repository layout

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | AI agent rules and the mandatory master Forge callback |
| `FORGE_APP.md` | first-class Forge App declaration, authority, and product boundary |
| `forge.app.yaml` | machine-readable app identity, contract, and HAL seam declaration |
| `APP_IDENTITY.md` | Forge Design Contract v0.2 identity record (DRAFT) |
| `DEPLOYMENT_PLAN.md` | source-only deployment plan; nothing deployed |
| `docs/development/ACTIVE_CAMPAIGN.md` | active v0.1.0 campaign and Factory build packet |
| `src/hal-website-status.js` | HAL website-status adapter seam: config, normalization, on-demand read |
| `src/website-lane.js` | Website lane and Overview website-health rendering with HAL provenance |
| `src/env.js` | guarded runtime-env accessor for build identity and seam configuration |
| `src/store.js` | ZGTX-owned company state only; never website status |
| `tests/` | `node --test` coverage for the seam, the lane copy, the no-monitoring boundary, and a real-DOM shell run |
| `.env.example` | documented HAL seam configuration |

## Development

```bash
npm install
npm run build
npm test
```

`npm run build` installs the build tooling on demand if it is missing, so a clean checkout builds without a separate install step. `npm test` needs no browser and no network.

## Status

The v0.1.0 source is in progress: the five-lane app shell and company lanes landed in C02, and the HAL website-status consumption seam landed in C03. `docs/development/ACTIVE_CAMPAIGN.md` is the authoritative build packet. No runtime is deployed and no deployment, Caddy, registry, or host change is in scope for this campaign.

## Contributing

Work on a dedicated branch and open a pull request. Source changes and deployment are separate operations. Read `AGENTS.md` and the master Forge documents in `muj-badr/The-Forge` before substantial work.
