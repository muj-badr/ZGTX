# Forge ZGTX — App Identity

Status: DRAFT
Last human review: none yet
Design contract: `0.2`

Everything in this document is a proposal until the owner approves it. Nothing here is human-approved, and no design implementation may treat it as an approved lock.

## Purpose

Give ZigguratX one honest, bounded home for company state, ZigguratX-only projects, ZigguratX company opportunities, and ZigguratX vision/strategy memory, plus a read-only projection of zigguratx.ca website status sourced from HAL.

ZGTX is a company lane, not a personal dashboard. v0.1 is functionality-first; visual maturation is later work.

## Primary objects

- company state
- ZigguratX project / initiative
- ZigguratX company opportunity (job, gig, contract, consulting, grant, program, partnership, client lead)
- ZigguratX vision / strategy memory entry (bet, target sector, capability, rejected direction, strategy change)
- HAL-sourced zigguratx.ca website status projection
- product version and build identity

## Primary actions

- read current company state at a glance
- add/edit/archive a ZigguratX project
- add/edit/archive a ZigguratX company opportunity
- record and revise vision, current bets, target sectors/capabilities, and rejected directions
- read website status with visible HAL provenance
- inspect product version and build/commit identity separately

## Primary browsing model

A company operating overview plus four focused company lanes, each a plain list or record view.

## Content grammar

Top-level composition grammar: **OVERVIEW / PROJECTS / OPPORTUNITIES / VISION / WEBSITE**

Approved surface grammars for v0.1:
- OVERVIEW: company state → active ZigguratX projects → ZigguratX opportunities → website health summary → current priorities
- PROJECTS: ZigguratX-only project/initiative stream → detail
- OPPORTUNITIES: ZigguratX-only company opportunity list → detail
- VISION: vision → strategic direction → current bets → target sectors/capabilities → rejected directions → strategy changes
- WEBSITE: HAL-sourced zigguratx.ca status → last observed → provenance → degraded state when unavailable

Dashboard justification:
- LIMITED. OVERVIEW is a company-state summary, not a personal KPI wall.

Grammar is locked to those five lanes for v0.1. Additional lanes are out of scope.

## Existing human decisions

- Human-facing name: **Forge ZGTX**
- Stable technical identity: `zgtx`
- Canonical repository: `muj-badr/Forge-ZGTX`
- v0.1 navigation is exactly `Overview | Projects | Opportunities | Vision | Website` (owner decision)
- HAL remains authoritative for zigguratx.ca monitoring; ZGTX only consumes a HAL projection (owner decision)
- No public surface assigned yet; `/zgtx` is reserved and nothing is deployed

## Candidate identity for owner approval

- Primary recognition palette: **CANDIDATE — structural graphite with a single ZigguratX-cyan signal accent** (UNREVIEWED)
- HoloGlyph concept: **CANDIDATE — Ziggurat Stack** (UNREVIEWED): a stepped form resolving into one clear apex
- Geometry: planar / tiered / low ornament
- Material: mostly opaque content planes; glass only where genuine layering occurs
- Background: flat / content-led
- Principle: **ZGTX states company facts plainly and never dramatizes or scores the person using it.**
- v0.1 prioritizes functionality and truthful provenance over visual maturation.

## Positive prompts

- Make company state, projects, opportunities, and vision immediately legible.
- Keep website status explicitly sourced from HAL, with unavailable state shown honestly.
- Keep company work visually distinct from personal Forge domains.
- Let ZGTX feel like a company record rather than a motivation surface.

## Negative prompts

- No generic KPI-card wall.
- No personal job-hunting, personal gig, or side-hustle affordance anywhere in the surface.
- No CRM pipeline theatre, lead scoring, forecasting, or invoicing styling.
- No monitoring controls, probe toggles, or scheduler configuration in ZGTX.
- No fabricated healthy website status.
- No decorative grid/HUD/cyberpunk fog.
- No design-polish work that delays the v0.1 company lanes.

## Action-label policy

Default:
- universally understood actions: icon-first;
- pointer-capable icon controls: hover/focus tooltip;
- icon-only controls: accessible name required;
- app-specific/ambiguous actions: text label is appropriate.

App-specific text actions:
- Archive
- Log bet
- Record decision

## Peer-control geometry

Control family:
- planar, tiered, practical touch targets

Peer controls of equivalent hierarchy share height, icon scale, alignment, padding rhythm, hit-target class, and material/edge language.

## Accent

Status:
- DRAFT

Family ID:
- UNRESOLVED

Family description:
- candidate: cool structural neutral with one ZigguratX signal accent used for identity, not for semantic state

Source:
- proposed by C01; requires owner approval

Dark/light notes:
- dark: graphite/near-black structure with the signal accent for recognition only
- light: cool neutral base with deep graphite structure and a darker accent for contrast

User accent override:
- NO

Cross-Forge collision:
- NOT_VERIFIED

Semantic state colors remain independent of recognition accent.

## HoloGlyph

Status:
- DRAFT

Canonical asset:
- UNRESOLVED

Meaning:
- candidate "Ziggurat Stack": accumulated tiers resolving into one clear apex; company building, not personal ascent

Source/reference:
- proposed by C01; requires owner approval

Canonical geometry:
- white on black: PENDING
- canvas: 100 x 100
- longest visible dimension: 70-80 target
- aspect ratio preserved: PENDING
- optical centering reviewed: PENDING

Small-size review:
- 64 px: PENDING
- 32 px: PENDING
- 24 px: PENDING
- 16 px: PENDING

## Platform icon assets

- favicon: NOT_READY
- PWA manifest icons: NOT_APPLICABLE for v0.1
- Apple touch icon: NOT_APPLICABLE for v0.1
- Apple/native app icon assets: NOT_APPLICABLE for v0.1
- Forge launcher/app switcher: NOT_READY

## Accessibility

Non-waivable regardless of stage:

- full keyboard operability;
- visible focus;
- semantic structure and landmarks per lane;
- status must not be conveyed by color alone — website health, availability, and degraded state need text;
- text and interactive-target contrast that holds in both dark and light;
- respect reduced-motion preference.

## Adoption

- Design contract: `0.2`
- Registry adoption: pending-verification
- Identity status: DRAFT
- v0.1 source surface: exists in `src/` (five lanes) and builds; it has not been reviewed by the owner and no deployed surface exists to verify against

This file is not evidence of design adoption. It becomes approved identity only when the owner reviews it and the real v0.1 surface exists to verify against.
