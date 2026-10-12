# ZGTX FRONTIER — owner-approved design & product direction

**Decision:** Approved by owner, 2026-10-12, from the **latest LIGHT ZGTX/ZigguratX Research–Innovation–Impact dashboard mockup** in the ZGTX ChatGPT project.
**Status:** DESIGN DIRECTION LOCKED; normal implementation refinement permitted. Do **not** treat former v0.1.0 company-only scope, dark cyan palette, five-tab layout, or placeholder Z brand mark as the new design authority.
**Target:** ZGTX next generation, proposed v0.2.0; source implementation through Factory. No public website redesign is authorized.

## Identity and mission

**ZigguratX** is the scientific startup: the external company, public identity, services, funding, partnerships and future research outputs. **ZGTX** is its private working environment: research/academia, pharmaceutical and biomedical science, data science, AI-assisted inquiry **and** company advancement. Research and business are **equally important**; company work must not be pushed into an inconspicuous afterthought. The product loop is:

scientific question → evidence/data/experiment → useful research capability/output → grant, credits, client, partner or service opportunity → resources for the next investigation.

ZGTX is not Forge Home, VITA (personal employment), MINT (unrelated consumer/tech gigs), or the public zigguratx.ca website.

## Approved visual direction (latest light-theme mockup)

Use the approved mockup's **composition, calm editorial feel, airy light surfaces and forest-green accent**, not the earlier dark/cyan science-console mockups.

- Light warm off-white/ivory background, deep pine/forest-green primary actions and navigation highlights, charcoal typography, understated grey lines, muted sage and restrained amber for semantic secondary attention. Example starting swatches only: `#F8F7F3` paper, `#FFFFFF` surfaces, `#182F2A` pine, `#2E8756` action, `#202928` text, `#E5E6E1` borders, `#D99F45` caution. Fine-tune with accessibility; do not switch back to cyan/violet neon.
- **Persistent slim left navigation, full-width top search/header, main editorial canvas, right utility/status rail** on desktop. At narrow widths collapse/simplify sidebar and stack panels while keeping primary actions reachable.
- **Main hero:** panoramic real-world mountain/landscape atmosphere with readable overlaid mission/vision statement, *Current Focus* inset and distinct `Continue Current Mission` / `View All Missions` actions. Use proper licensed/free imagery or an abstract CSS atmosphere; do not ship a random copyrighted/watermarked picture or a fake scientific dataset.
- Sidebar grouping and labels visible in the approved mockup:
  - RESEARCH: Missions; Library (Zotero); Notebook; Agents; Datasets & Lab; Reports & Outputs.
  - COMPANY: Opportunities; Funding & Grants; Proposals; Services & Pipeline; Partners & Collaborations.
  - INTELLIGENCE: Scientific Feed; Market & Industry; Regulatory & Policy; AI & Compute (APIs).
  - OPERATIONS: Website (HAL); Mail (VOX); Tasks (FLOW).
- **Home geometry:** large atmospheric mission hero; compact Research Missions cards below; right rail stacking `ZigguratX Status`, `Opportunities`, `Funding & Grants`, `AI & Compute`, `Upcoming Deadlines`; lower area shows `Recent Research Activity` and `Intelligence Feed`. Compact source-provenance, meaningful status badges, and clear actions; not a sea of interchangeable generic cards.
- Accessible readable typography, icon-first familiar controls, clear keyboard/focus behavior, honest loading/errors, polished empty states, desktop and mobile. Distinctive scientific/editorial aesthetic without sci-fi HUD theatrics.
- The mockup is **directional, not a pixel-perfect screenshot specification**. Its titles, people, projects, papers, organization names, metrics, funding counts, grants, provider quotas, dates and deadlines are illustrative. **No fabricated production records, research outcomes, visitors, grant dates, credits or agent activity.**
- App's visual brand may be refined later; approval is for this look and information architecture, not a new legal/company logo, unverified claim, or content asset.

## Functional meaning of the design

- **Research:** missions, linked Zotero papers/references, trustworthy paper discovery, project-scoped Markdown scientific notebook, methods/findings/limitations/citations/evidence comparisons, on-demand scientific agents and data/lab entry points. Missions must connect to notes, evidence and outputs, not just progress rings.
- **Company & funding:** search/track eligible grants, research funding, fellowships/incubators and **startup AI/cloud API credit programs**; store eligibility/source/deadline, evidence-backed program records, application requirements, drafts, versions, submission status, follow-ups and credit allocation/usage when available. Help prepare applications, not pretend they were submitted. No autonomous external submissions without the owner's review/authorization.
- **Company opportunities:** find professional research/pharma/data/AI consulting and collaboration/client leads for **ZigguratX's services**; qualify prospects, manage services and the proposal pipeline, prepare source-backed pitches/proposals, follow-ups and partnerships. Do not mix personal jobs (VITA) or unrelated consumer gigs (MINT).
- **Intelligence:** topic-specific scientific feeds plus funding, market, regulatory and AI/tool/provider updates, with provenance and relevance to an actual mission or company opportunity.
- **Utilities:** small but real website/traffic status and VOX unread mail/FLOW scoped tasks; reuse HAL/VOX/FLOW via declared interfaces. Missing integration = truthful disconnected state, never mock counts or pretend success.
- **Shared backbones:** use upstream Zotero, TOME/Memos, FLOW, VOX, HAL, and SEEK/WIRE where they genuinely have a working interface; don't fork their databases or duplicate their authority. ZGTX owns mission/evidence linkage, grants/applications, company opportunities/pipeline and its scoped view.
- **Data integrity:** replace `localStorage` as the sole home of valuable professional/research records with a simple persistent per-user store. Preserve/migrate existing v0.1 records, including browser-local data where possible; use Forge ID authorization on any backend. Secrets and private upstream API tokens stay server-side.
- **AI:** free/FOSS/local-first where practical, opt-in provider credits; bounded source-grounded agent workflows with explicit citation/provenance and uncertainty. No fake completed scientific analysis or findings.
- **Operational constraint:** keep source build and actual deployment/cutover separate. Do not make the old Mini hosting assumption; check current `muj-badr/The-Forge/infra/deployments.yaml` and live routing before deploying.

## Implementation guidance

Build the **functional** design the owner approved, not a polished mock landing page. Prioritize end-to-end useful flows (mission→reference→note/evidence→output; funding lead→application draft→tracked follow-up; client lead→service proposal→pipeline) over breadth of inert placeholders. Code and documentation should reflect the expanded research **and** business direction. Existing unapproved v0.1 visual candidates and company-only exclusions are superseded for this next generation.

No unrelated Forge Apps, public zigguratx.ca website changes, or arbitrary new paid APIs are part of this approval.
