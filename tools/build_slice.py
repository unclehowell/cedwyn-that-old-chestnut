#!/usr/bin/env python3
"""Build this webapp's federated slice from its backend database.

Input : public/_db/view.json  (generated from the central catalogue by
        chestnut_sync.py; never hand-edited)
Output: public/_db/slice.json

The slice stores every chestnut record whole, with a fingerprint
(sha256 of the record exactly as held), plus the list of central
catalogue records (EV-...) those chestnuts cite. At sync time the full
payload of each cited EV record is pulled from the centre into
"cited_records"; until that pull runs, an entry says so plainly instead
of pretending to hold it. Union of all webapp slices, deduplicated by
record id + fingerprint, rebuilds the centre.
"""
import hashlib, json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
view_p = root / "public/_db/view.json"
out_p = root / "public/_db/slice.json"

def fingerprint(record):
    blob = json.dumps(record, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()

def main():
    view = json.loads(view_p.read_text(encoding="utf-8"))
    chestnuts = view.get("chestnuts", [])
    cited = sorted({ev for c in chestnuts for ev in (c.get("evidence") or [])})
    previous = {}
    if out_p.exists():
        old = json.loads(out_p.read_text(encoding="utf-8"))
        previous = {r.get("id"): r for r in old.get("cited_records", []) if r.get("payload")}
    slice_doc = {
        "webapp": "that-old-chestnut",
        "route": "https://bucklerfamily.estate/that-old-chestnut/",
        "mirror": "https://unclehowell.github.io/cedwyn-that-old-chestnut/",
        "central_database": "catalogue records; chestnuts are kind foi_finding in data/core/records/foi-chestnuts.json",
        "slice_rule": "Only the FOI/EIR reply findings this page shows, whole, plus the central catalogue records they cite. No private correspondence, no officer names, no CRM.",
        "sync": "Symlink-type: chestnut_sync.py regenerates view.json from the centre; this script fingerprints each record. A fingerprint that differs from the centre flags the slice stale and the flywheel re-syncs. Nothing is copied by hand.",
        "raid_rebuild": "Each record stored whole with id + fingerprint; union of all webapp slices deduplicated by id + fingerprint rebuilds the central catalogue.",
        "source_generated": (view.get("meta") or {}).get("generated"),
        "counts": {
            "chestnuts": len(chestnuts),
            "cited_catalogue_records": len(cited),
            "chestnuts_without_evidence_link": [c["id"] for c in chestnuts if not c.get("evidence")],
        },
        "records": [{"id": c["id"], "fingerprint": fingerprint(c), "record": c} for c in chestnuts],
        "cited_records": [
            previous.get(ev) or {"id": ev, "payload": None,
                                  "status": "pull full record from centre at next sync"}
            for ev in cited
        ],
    }
    out_p.write_text(json.dumps(slice_doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"slice: {len(chestnuts)} chestnuts whole, {len(cited)} cited catalogue records, "
          f"without evidence link: {slice_doc['counts']['chestnuts_without_evidence_link']}")

if __name__ == "__main__":
    sys.exit(main())
