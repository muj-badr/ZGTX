"""On-demand lookups in public science APIs: Europe PMC (literature) and ChEMBL (compound activity)."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from zgtx import __version__


def _user_agent() -> str:
    contact = os.environ.get("ZGTX_CONTACT", "").strip()
    return f"zgtx/{__version__} (+https://github.com/muj-badr/ZGTX{'; ' + contact if contact else ''})"


MAX_BYTES = 5 * 1024 * 1024


def _get_json(url: str, timeout: float = 10.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": _user_agent(), "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("upstream response too large")
        return json.loads(raw.decode("utf-8"))


def lookup_europepmc(query: str, limit: int = 8) -> dict[str, Any]:
    q = query.strip()
    if len(q) < 2:
        raise ValueError("Query must be at least 2 characters")
    params = urllib.parse.urlencode({"query": q, "format": "json", "pageSize": str(min(max(limit, 1), 15)), "resultType": "core"})
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    payload = _get_json(url, timeout=12.0)
    rows = []
    for item in (payload.get("resultList") or {}).get("result") or []:
        pmid = str(item.get("pmid") or "")
        pmcid = str(item.get("pmcid") or "")
        doi = str(item.get("doi") or "")
        pub_type = "preprint" if item.get("source") == "PPR" else "journalArticle"
        rows.append({
            "pmid": pmid or (str(item.get("id") or "") if pub_type == "preprint" else ""),
            "pmcid": pmcid,
            "doi": doi,
            "title": str(item.get("title") or "Untitled").strip(),
            "authors": str(item.get("authorString") or "").strip(),
            "venue": str(item.get("journalTitle") or item.get("bookOrReportDetails", {}).get("publisher") or ("Preprint" if pub_type == "preprint" else "")),
            "year": str(item.get("pubYear") or ""),
            "source_type": pub_type,
            "is_open_access": item.get("isOpenAccess") == "Y",
            "url": f"https://europepmc.org/article/MED/{pmid}" if pmid else (f"https://doi.org/{doi}" if doi else ""),
        })
    return {
        "source": "Europe PMC REST",
        "query": q,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "results": rows,
    }


def lookup_chembl(query: str, limit: int = 8) -> dict[str, Any]:
    """Query ChEMBL molecule then fetch real assay activities preserving units, relation, assay ID, and organism."""
    q = query.strip()
    if len(q) < 2:
        raise ValueError("Compound query must be at least 2 characters")
    mol_url = f"https://www.ebi.ac.uk/chembl/api/data/molecule/search.json?q={urllib.parse.quote(q)}&limit=3"
    mol_data = _get_json(mol_url, timeout=12.0)
    mols = mol_data.get("molecules") or []
    if not mols:
        return {"source": "ChEMBL REST", "query": q, "molecule": None, "activities": []}

    mol = mols[0]
    chembl_id = str(mol.get("molecule_chembl_id") or "")
    pref_name = str(mol.get("pref_name") or q)
    props = mol.get("molecule_properties") or {}
    formula = str(props.get("full_molformula") or "")

    act_params = urllib.parse.urlencode({
        "molecule_chembl_id": chembl_id,
        "standard_type__in": "IC50,Ki,EC50,Kd",
        "limit": str(min(max(limit, 1), 15)),
    })
    act_url = f"https://www.ebi.ac.uk/chembl/api/data/activity.json?{act_params}"
    act_data = _get_json(act_url, timeout=12.0)
    activities = []
    for a in act_data.get("activities") or []:
        if not a.get("standard_value"):
            continue
        activities.append({
            "activity_id": str(a.get("activity_id") or ""),
            "compound": pref_name,
            "formula": formula,
            "chembl_id": chembl_id,
            "target": str(a.get("target_pref_name") or "Unknown target"),
            "organism": str(a.get("target_organism") or "Unknown organism"),
            "assay_id": str(a.get("assay_chembl_id") or ""),
            "activity_type": str(a.get("standard_type") or ""),
            "relation": str(a.get("standard_relation") or "="),
            "value": str(a.get("standard_value") or ""),
            "units": str(a.get("standard_units") or ""),
            "source_doc": str(a.get("document_chembl_id") or ""),
            "assay_description": str(a.get("assay_description") or "")[:180],
        })
    return {
        "source": "ChEMBL REST",
        "query": q,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "molecule": {"chembl_id": chembl_id, "name": pref_name, "formula": formula},
        "activities": activities,
    }


def fetch_work(doi: str = "", pmid: str = "") -> dict[str, Any] | None:
    """Look up one paper by DOI or PubMed ID in Europe PMC; None if not found."""
    if doi:
        query = f'DOI:"{doi.strip()}"'
    elif pmid:
        query = f"EXT_ID:{pmid.strip()} AND SRC:MED"
    else:
        raise ValueError("doi or pmid is required")
    rows = lookup_europepmc(query, limit=1)["results"]
    return rows[0] if rows else None
