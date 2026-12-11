# ZGTX

**A provenance ledger for research projects.** Every claim points at the source it came from, every analysis run leaves a receipt, every go/no-go gate and decision is logged, and the whole project exports as an [RO-Crate](https://www.researchobject.org/ro-crate/). AI agents can read and add to it over [MCP](https://modelcontextprotocol.io), with their name on everything they write.

- **Pure Python standard library.** No dependencies, one SQLite file, runs on a laptop or a small server.
- **Claims with counterpoints.** A claim carries its source, reading scope (abstract only, full text, code), limitations and the strongest counterpoint. When a source or dataset changes, its claims are flagged stale.
- **Run receipts.** `zgtx run <mission> -- python analysis.py` runs your command and records the command, the git commit, the SHA-256 of declared inputs and outputs, the host, peak memory and the result.
- **Agents with a paper trail.** Any MCP client (Claude, Codex, Gemini, local agents) can search Europe PMC and ChEMBL, add sources, claims, ideas, decisions and runs. Each project decides whether agent entries go straight in or wait as drafts until a person approves them.
- **Sign-in your way.** Local single user, behind any reverse proxy that sets a user header (oauth2-proxy, Authelia, Authentik, Cloudflare Access…), or built-in OpenID Connect against any provider (Google, Okta, Keycloak, Pocket ID…).
- **Add-ons and themes.** Extra tables, API routes, UI tabs and a different look live outside the core, so your private setup runs the exact release everyone else downloads.

## Quick start

```bash
pip install git+https://github.com/muj-badr/ZGTX
zgtx mission add "Does the replay leak future time points?" --agent-entries review
zgtx mission list
zgtx serve            # http://127.0.0.1:8765
```

Data lives in `~/.local/share/zgtx` (change it with `ZGTX_DATA_ROOT` or `--data-root`).

## How a project fits together

| Thing | What it records |
|---|---|
| **Mission** | The research question, a frozen protocol (stored with its SHA-256), status, next action, last decision, and how agent entries are handled. |
| **Source** | A paper or dataset: DOI, PMID, authors, venue, year, Zotero key, how much of it was read. `zgtx source add M --doi …` fills the details from Europe PMC. |
| **Claim** | A statement, the source behind it, reading scope, study context, limitations, counterpoint, author, review state, stale flag. |
| **Gate** | A named check (`G1 · No leakage`) with a state: pass, fail, in-progress, pending, deferred. |
| **Decision** | What was decided, the alternatives, the rationale and the next step. |
| **Run** | A receipt from `zgtx run`: command, commit, input and output hashes, host, memory, result. |
| **Change log** | Every write, with who made it and whether they were a person or an agent. |

Export a mission with `zgtx export M` (or the **Export RO-Crate** button): `ro-crate-metadata.json`, the protocol, claims, decisions, runs, a BibTeX file, and an `EXCLUSIONS.md` listing what was deliberately left out (raw data, copyrighted PDFs). The same `mission.json` restores into any ZGTX database.

## Agents (MCP)

**Local agent, local database** (stdio):

```json
{ "mcpServers": { "zgtx": { "command": "zgtx", "args": ["mcp", "--as", "claude"] } } }
```

**Remote server** (Streamable HTTP at `/mcp`): create a token on the server, then give the agent the URL and the token.

```bash
zgtx token add claude --kind agent      # prints the token once
```

```json
{ "mcpServers": { "zgtx": { "type": "http", "url": "https://zgtx.example.org/mcp",
  "headers": { "Authorization": "Bearer zgtx_…" } } } }
```

Tools: `list_missions`, `get_mission`, `search_literature` (Europe PMC), `lookup_compound` (ChEMBL), `add_source`, `add_claim`, `add_idea`, `add_decision`, `record_run`.

Every mission is set to one of two modes, chosen when it is created and changeable in Settings:

- **review**: agent claims and decisions are saved as drafts (`Draft by claude`). A draft decision does not change the mission's next action until a person approves it.
- **direct**: they go straight in, marked `Entered by claude · not reviewed`.

Agents can never mark their own work as reviewed, change a mission's mode, or run bulk imports.

## Sign-in

| `ZGTX_AUTH` | Who is signed in | Use it for |
|---|---|---|
| `none` (default) | `ZGTX_OWNER` (default `owner`) | One person on their own machine. Refuses to listen beyond `127.0.0.1` unless `ZGTX_ALLOW_OPEN=1`. |
| `proxy` | The first non-empty header in `ZGTX_PROXY_HEADERS` (default `X-Forwarded-User, X-Auth-Request-User, Remote-User`) | Behind a reverse proxy that does the sign-in. ZGTX must only be reachable through the proxy, so it refuses non-loopback addresses unless `ZGTX_ALLOW_OPEN=1`. |
| `oidc` | The person who signed in with your OpenID Connect provider | Built-in sign-in. Needs `ZGTX_OIDC_ISSUER`, `ZGTX_OIDC_CLIENT_ID`, `ZGTX_PUBLIC_URL`; optional `ZGTX_OIDC_CLIENT_SECRET` and `ZGTX_OIDC_ALLOWED` (emails or subject IDs). Register `<ZGTX_PUBLIC_URL>/auth/callback` as the redirect URI. |

In every mode, `Authorization: Bearer <token>` works for agents and scripts. If your proxy only lets a certain path through without its own sign-in (for example `/agents`), set `ZGTX_TOKEN_PREFIX=/agents`: requests under it accept tokens only, never proxy headers or cookies, and `/agents/mcp` or `/agents/api/…` reach the normal routes. Tokens are stored only as SHA-256 hashes; `zgtx token list` and `zgtx token revoke NAME` manage them. Browser sessions must send JSON, which blocks cross-site form posts.

## The command line

```text
zgtx init | serve | mcp --as NAME
zgtx lookup europepmc|chembl QUERY
zgtx mission list | mission add TITLE --agent-entries review|direct [--question …]
zgtx source add MISSION --doi … | --pmid … | --title …
zgtx claim add MISSION "statement" [--source ID --counterpoint … --limitations …]
zgtx gate set MISSION CODE pass|fail|in-progress|pending|deferred [--name …]
zgtx run MISSION [--input FILE]… [--output FILE]… -- COMMAND…
zgtx export MISSION [-o file.zip]
zgtx zotero sync [--path ~/Zotero/zotero.sqlite]
zgtx token add NAME --kind agent|person | token list | token revoke NAME
```

`zgtx run` and `zgtx zotero sync` can send to a remote server instead of the local database: set `ZGTX_SERVER` and `ZGTX_TOKEN` (a person token) in the environment or in `~/.config/zgtx/client.env`. Raw data never leaves your machine; only hashes and metadata are sent. If your command prints a JSON object on its last line, its `gate_status` and `summary` go on the receipt.

## Add-ons and themes

An add-on is any importable Python module with a `setup(ctx)` function, listed in `ZGTX_ADDONS`:

```python
def setup(ctx):
    ctx.schema("CREATE TABLE IF NOT EXISTS grants (id TEXT PRIMARY KEY, title TEXT NOT NULL)")

    @ctx.route("GET", r"/api/grants")
    def grants(req):                       # req.actor, req.body, req.query, req.match, req.db_path
        return 200, {"grants": []}

    ctx.state(lambda db_path: {"grants": []})          # merged into GET /api/state
    ctx.script("grants_tab.js")                         # served in /addons.js
    ctx.export(lambda db_path, mission_id: {})         # extra keys in an RO-Crate's mission.json
    ctx.ingest(lambda db_path, payload, actor: None)   # sees bulk imports and restores
```

The script can add a tab to the web app (`window.ZGTX` also offers `api`, `esc`, `toast`, `showModal`, `closeModal` and `refresh`):

```js
ZGTX.registerTab({ id: "grants", label: "Grants",
  render: (state, mission) => `<p>${ZGTX.esc(mission.title)}</p>`,
  wire: (state, mission) => {} });
```

`ZGTX_THEME_DIR` points at a folder whose files replace the built-in web files with the same name (for example your own `index.html`, logo and CSS). See [`tests/fixtures/sample_addon.py`](tests/fixtures/sample_addon.py) for a working example.

## All settings

`ZGTX_DATA_ROOT`, `ZGTX_HOST` (127.0.0.1), `ZGTX_PORT` (8765), `ZGTX_AUTH`, `ZGTX_PROXY_HEADERS`, `ZGTX_OIDC_ISSUER`, `ZGTX_OIDC_CLIENT_ID`, `ZGTX_OIDC_CLIENT_SECRET`, `ZGTX_OIDC_SCOPES`, `ZGTX_OIDC_ALLOWED`, `ZGTX_PUBLIC_URL`, `ZGTX_SESSION_SECRET` (otherwise a random key is kept in the data folder), `ZGTX_OWNER`, `ZGTX_ORG` (RO-Crate affiliation), `ZGTX_ADDONS`, `ZGTX_THEME_DIR`, `ZGTX_CONTACT` (added to the User-Agent sent to Europe PMC and ChEMBL), `ZGTX_ALLOW_OPEN`, `ZGTX_TOKEN_PREFIX`, `ZGTX_COMMIT` (shown by `/api/health`, for deploy checks).

## Development

```bash
python -B -m unittest discover -s tests -v
```

Python 3.10 or newer, standard library only. Please keep it that way: a pull request that adds a runtime dependency needs a very good reason.

## Citing

See [CITATION.cff](CITATION.cff).

## License

[MIT](LICENSE)
