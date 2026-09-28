# Forge ZGTX — Deployment Plan

Status: SOURCE-ONLY
Last updated: 2026-09-28
App: Forge ZGTX (`app_id: zgtx`)
Campaign: `zgtx-v010`

## Current state

Nothing is deployed. ZGTX has no runtime, no host, no reverse-proxy route, and no Forge App Registry entry.

The v0.1.0 source is complete and validated in this repository: a static web UI for `Overview | Projects | Opportunities | Vision | Website`, ZGTX-owned company state/projects/opportunities/vision, a read-only HAL website projection, and separately inspectable product version and build/commit identity. Source completion is not deployment, and nothing in this plan has been executed.

## Authority

`muj-badr/The-Forge` is authoritative for deployment, hosting, routing, and registry policy. This plan may not redefine it.

Deployment is a separate operation from source development. No commit, pull request, merge, or Factory job in the `zgtx-v010` campaign authorizes a deployment.

## Intended v0.1 runtime

The lightest runtime that satisfies the company lane:

- small static web UI for `Overview | Projects | Opportunities | Vision | Website`;
- minimal local persistence for company state, projects, opportunities, and vision, owned by ZGTX;
- no probes, schedulers, polling workers, or monitoring state inside ZGTX;
- a read-only HAL client for zigguratx.ca status, configured by endpoint, with truthful unavailable/degraded empty state;
- a health endpoint plus separately inspectable product `version` and `build`/`commit` identity.

The exact stack is selected in C02 and is expected to be a small static/Vite-style frontend with only the minimal backend required for stable `forge_user_id` ownership and authorization.

## Data authority

| Concern | Authority |
| --- | --- |
| company state | ZGTX |
| projects | ZGTX |
| opportunities | ZGTX |
| vision / strategy memory | ZGTX |
| zigguratx.ca monitoring and status | HAL |
| Forge identity and cross-app authorization | Forge Core |
| personal job hunting and personal side-hustles | VITA |

ZGTX reads HAL for website status only. ZGTX never writes to HAL-owned monitoring state and never reads another Forge App's private database or source.

## Phases

Each phase requires separate explicit owner authorization. Do not run ahead.

1. Source v0.1 in this repository. No host impact. — complete.
2. Verify source validation and accessibility. No host impact. — declared `npm run build` and `npm test` pass; no deployed surface exists to verify in a browser yet.
3. Owner-approved first runtime on a private/localhost-bound host, if the owner wants one.
4. Owner-approved Forge App Registry entry for `zgtx`.
5. Owner-approved public exposure and routing under the Forge ID boundary.

## Deferred until owner authorization

- Forge App Registry mutation for `zgtx`
- container/image build and publish
- host or runtime provisioning
- Caddy / reverse-proxy route creation
- HTTPS certificate issuance and public DNS
- Forge ID cutover for ZGTX
- Forge launcher/switcher registration

## Constraints

- Do not bake secrets or gateway keys into images, source, or build output.
- Any backend authorization must key on stable `forge_user_id` at the Forge boundary.
- Persist ZGTX-owned data outside replaceable container and source state.
- Expose product version and build identity separately, and keep them honest.
- Never fabricate website status. A missing HAL signal is unavailable/degraded, not healthy.

## Change rule

Runtime or host changes are made on a dedicated branch through a reviewed change, never by editing a live host to change source, and never as a side effect of ordinary source work.

## Campaign note

`zgtx-v010` C04 re-read this plan and changed nothing in it. The only runtime-adjacent files added during the campaign are `vite.config.js` and `scripts/build-identity.mjs`; they decide what version and commit the bundle declares and start no server, publish no image, and change no route. `tests/v0-1-scope.test.js` fails if a deployment, host, registry, or monitoring artifact ever appears in this repository.
