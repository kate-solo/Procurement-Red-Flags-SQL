"""Small extract for the automated tests: about 250 tenders with every official reference and id replaced by a running number."""
import hashlib, json, re

rows = [json.loads(line) for line in open("data/raw/records.jsonl")]
rows = [r for r in rows if r["tender"]]
rows.sort(key=lambda r: hashlib.md5(r["ref"].encode()).hexdigest())
competitive = [r for r in rows if r["tender"]["method"] != "limited"][:120]
direct = [r for r in rows if r["tender"]["method"] == "limited"][:130]
numbers = {}


def hide(value):
    """Replaces ids (32 hex characters) and official references anywhere in the record; the same id always gets the same number."""
    if isinstance(value, dict):
        return {k: hide(v) for k, v in value.items()}
    if isinstance(value, list):
        return [hide(v) for v in value]
    if isinstance(value, str) and (re.fullmatch(r"[0-9a-f]{32}", value) or value.startswith("UA-")):
        return f"id{numbers.setdefault(value, len(numbers) + 1)}"
    return value


sample = [hide(r) for r in competitive + direct]
with open("data/sample/records.jsonl", "w") as f:
    for r in sample:
        f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
json.dump({"contracts": {c["contract_ref"]: r["ref"] for r in sample for c in r["contracts"]}, "portal_totals": {}}, open("data/sample/contract_list.json", "w"))
print(len(sample), "tenders,", len(numbers), "ids replaced")
