#!/usr/bin/env python3
"""
Generate submission.jsonl for the 30 canonical test pairs.

Reads dataset/expanded/*, runs bot.compose for each (merchant, trigger, customer)
pair, and writes one JSON line per test pair.

Run:  python -X utf8 make_submission.py
"""

import glob
import json

import bot  # noqa: E402  (local module)


def load_folder(folder, key):
    out = {}
    for f in glob.glob(folder + "/*.json"):
        d = json.load(open(f, encoding="utf-8"))
        out[d[key]] = d
    return out


def main():
    base = "dataset/expanded"
    cats = load_folder(base + "/categories", "slug")
    merchants = load_folder(base + "/merchants", "merchant_id")
    customers = load_folder(base + "/customers", "customer_id")
    triggers = load_folder(base + "/triggers", "id")

    pairs = json.load(open(base + "/test_pairs.json", encoding="utf-8"))["pairs"]
    lines = []
    for p in pairs:
        t = triggers[p["trigger_id"]]
        m = merchants[p["merchant_id"]]
        c = cats[m["category_slug"]]
        cu = customers.get(p["customer_id"])
        msg = bot.compose(c, m, t, cu)
        row = {
            "test_id": p["test_id"],
            "body": msg["body"],
            "cta": msg["cta"],
            "send_as": msg["send_as"],
            "suppression_key": msg["suppression_key"],
            "rationale": msg["rationale"],
        }
        lines.append(row)

    with open("submission.jsonl", "w", encoding="utf-8") as f:
        for row in lines:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote submission.jsonl ({len(lines)} rows)")


if __name__ == "__main__":
    main()
