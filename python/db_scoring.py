import json
import os


def load_hosting_db_map():
    path = os.path.join(os.path.dirname(__file__), "..", "data", "hosting_db_map.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def enrich_databases(data, hosting_summary):
    hosting_map = load_hosting_db_map()
    providers = hosting_summary.get("providers", []) if hosting_summary else []
    dbs = data.get("databases", [])
    existing = {d.get("name") for d in dbs}

    for prov in providers:
        prov_l = prov.lower()
        for key, val in hosting_map.items():
            if key in prov_l:
                name = val["db"]
                if name not in existing:
                    dbs.append({
                        "name": name,
                        "note": f"Inferred from hosting/DNS: {prov}",
                        "confidence": val["confidence"],
                    })
                    existing.add(name)
    data["databases"] = dbs
    data["hosting_providers"] = providers
    data["dns_records"] = hosting_summary.get("records") if hosting_summary else None
    return data