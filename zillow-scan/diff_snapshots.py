#!/usr/bin/env python3
"""Compare two days of Zillow seller-lead snapshots and write the new leads.

Each snapshot folder holds one JSON file per search:
  fsbo.json, preforeclosure.json, stale-price-cut-120d.json
A file is either a raw Zillow property search result ({"results": [{"result": {...}}]})
or a plain list of {"a", "c", "p", "t", "bd", "ba", "u"} records.

Usage:
  python3 diff_snapshots.py <yesterday_dir> <today_dir> <out_csv>
"""
import csv
import json
import os
import sys

SEARCHES = {
    "fsbo.json": "FSBO",
    "preforeclosure.json": "Pre-foreclosure",
    "stale-price-cut-120d.json": "Stale listing",
}


def load(path):
    """Return {url: record} for one snapshot file, or {} if it is missing."""
    if not os.path.exists(path):
        return {}
    data = json.load(open(path))
    homes = {}
    if isinstance(data, dict):
        for item in data.get("results", []):
            r = item.get("result", {})
            if r.get("newConstruction", {}).get("premierBuilder"):
                continue  # builder spec homes are not seller leads
            addr = r.get("formattedAddress", {})
            url = r.get("homeDetailsPageUrl", "").split("?")[0]
            homes[url] = {
                "address": addr.get("line1", ""),
                "city": addr.get("city", ""),
                "price": r.get("price", {}).get("filteredPrice", ""),
                "type": r.get("homeType", ""),
                "url": url,
            }
    else:
        for r in data:
            url = r["u"].split("?")[0]
            homes[url] = {"address": r["a"], "city": r["c"], "price": r["p"],
                          "type": r["t"], "url": url}
    return homes


def diff(old_dir, new_dir):
    leads = []
    for fname, signal in SEARCHES.items():
        old = load(os.path.join(old_dir, fname))
        new = load(os.path.join(new_dir, fname))
        if signal == "Stale listing":
            # A stale listing that vanished may have expired or been withdrawn:
            # that seller is now free to contact. Pending sales also vanish,
            # so check status on Zillow before calling.
            for url in old.keys() - new.keys():
                leads.append(("A - call now", "Stale listing dropped off (likely expired)",
                              old[url], "Check Zillow: if not pending/sold, call the owner"))
        else:
            tier, step = (("A - call now", "Call or knock with the FSBO script")
                          if signal == "FSBO" else
                          ("B - mail / door knock", "Send pre-foreclosure letter"))
            for url in new.keys() - old.keys():
                leads.append((tier, "New " + signal, new[url], step))
            if signal == "FSBO":
                for url in old.keys() - new.keys():
                    leads.append(("Info", "FSBO dropped off", old[url],
                                  "May have listed or sold; check before calling"))
    return leads


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    old_dir, new_dir, out_csv = sys.argv[1:]
    leads = diff(old_dir, new_dir)
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Tier", "Signal", "Address", "City", "Price", "Type", "Next step", "Zillow link"])
        for tier, signal, h, step in sorted(leads, key=lambda x: x[0]):
            w.writerow([tier, signal, h["address"], h["city"], h["price"], h["type"], step, h["url"]])
    print(f"{len(leads)} changes written to {out_csv}")


if __name__ == "__main__":
    main()
