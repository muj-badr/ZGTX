# Forge ZGTX — v0.2.0 Research + Company Workbench

APP_ID: zgtx
VERSION: 0.2.0
STATUS: SOURCE IMPLEMENTATION
DESIGN AUTHORITY: `docs/design/FRONTIER_APPROVED.md`

## Delivered scope

- Approved warm-light/forest-green responsive composition with grouped Research, Company, Intelligence and Operations navigation.
- Mission home hero, mission cards, recent research activity, intelligence, company status, opportunities, funding, AI/compute truth state and deadlines.
- Authenticated owner-scoped SQLite records for missions, notes, references, evidence model, funding, leads, proposals, datasets, reports and settings.
- Fail-closed trusted Forge proxy identity boundary; no browser-submitted owner identity.
- One-time preservation/import of v0.1 browser-local company records.
- Europe PMC discovery with visible source provenance; server-only on-demand Zotero adapter.
- User-invoked investigation that retrieves real references and saves a note without inventing synthesis when no model provider is configured.
- Funding/startup credit and ZigguratX service lead/proposal tracking; no autonomous submission.
- Existing on-demand read-only HAL projection retained; VOX/FLOW and unavailable intelligence interfaces render disconnected.

## Deployment prerequisite

The release runner must provide persistent SQLite storage and a Forge ID proxy that strips client identity headers and injects the configured trusted identity header. Optional Zotero credentials remain server-side. No deployment or live credential verification is performed by this source campaign.
