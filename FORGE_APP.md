# Forge App

- app_id: `zgtx`
- name: **Forge ZGTX**
- Forge contract: `0.2`
- current app version: `0.2.0`
- canonical repository: `muj-badr/Forge-ZGTX`

Forge ZGTX is ZigguratX's private scientific R&D and startup execution workbench. Research and company advancement are equal parts of one loop: question → evidence/data/experiment → useful output → grant, credits, client, partner or service opportunity → resources for the next investigation.

ZGTX owns authenticated user-scoped missions, mission/reference/note/evidence linkage, funding and startup credit application tracking, ZigguratX service leads and proposals, datasets, reports and settings. Forge Core owns identity and authorization. HAL owns website monitoring; VOX owns mail; FLOW owns tasks. Cross-app access uses declared interfaces only.

The v0.2 source includes a warm-light/forest-green responsive workbench, SQLite persistence through a same-origin API, v0.1 browser-record migration, Europe PMC discovery, a server-secret Zotero adapter, honest disconnected integration states and user-invoked source retrieval. It does not redesign public zigguratx.ca, submit external applications, invent citations or statuses, or perform deployment.

Deployment remains a separate runner-side operation. The runtime prerequisite is a persistent writable SQLite path behind a Forge ID proxy that strips client identity headers and injects the configured trusted user header after authentication.
