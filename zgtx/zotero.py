"""Read-only index of a local Zotero library (metadata only; attachments are never read)."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_ZOTERO = Path.home() / "Zotero" / "zotero.sqlite"


def read_local_zotero(zotero_db: Path = DEFAULT_ZOTERO) -> list[dict[str, Any]]:
    """Copy zotero.sqlite to a temp file (Zotero keeps it locked) and read item metadata read-only."""
    if not zotero_db.is_file():
        return []
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp) / "zotero.sqlite"
        shutil.copy2(zotero_db, snap)
        con = sqlite3.connect(f"file:{snap}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        rows = con.execute("""
            SELECT i.itemID, i.key AS item_key, it.typeName AS item_type,
                   MAX(CASE WHEN f.fieldName = 'title' THEN v.value END) AS title,
                   MAX(CASE WHEN f.fieldName = 'date' THEN v.value END) AS pub_date,
                   MAX(CASE WHEN f.fieldName = 'DOI' THEN v.value END) AS doi,
                   MAX(CASE WHEN f.fieldName = 'url' THEN v.value END) AS url,
                   GROUP_CONCAT(DISTINCT c.collectionName) AS collections
            FROM items i
            JOIN itemTypes it ON it.itemTypeID = i.itemTypeID
            LEFT JOIN itemData id ON id.itemID = i.itemID
            LEFT JOIN fields f ON f.fieldID = id.fieldID
            LEFT JOIN itemDataValues v ON v.valueID = id.valueID
            LEFT JOIN collectionItems ci ON ci.itemID = i.itemID
            LEFT JOIN collections c ON c.collectionID = ci.collectionID
            WHERE it.typeName NOT IN ('attachment', 'note', 'annotation')
            GROUP BY i.itemID
            HAVING title IS NOT NULL AND title != ''
            ORDER BY i.itemID DESC
        """).fetchall()
        out = []
        for r in rows:
            creators = con.execute("""
                SELECT cr.lastName FROM itemCreators ic
                JOIN creators cr ON cr.creatorID = ic.creatorID
                WHERE ic.itemID = ? ORDER BY ic.orderIndex LIMIT 3
            """, (r["itemID"],)).fetchall()
            auth = ", ".join(c["lastName"] for c in creators if c["lastName"])
            year = str(r["pub_date"] or "")[:4]
            out.append({
                "item_key": r["item_key"],
                "collection": str(r["collections"] or ""),
                "title": str(r["title"]),
                "authors": auth,
                "year": year,
                "item_type": str(r["item_type"]),
                "doi": str(r["doi"] or ""),
                "url": str(r["url"] or ""),
            })
        con.close()
        return out
