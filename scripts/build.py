#!/usr/bin/env python3
"""Deterministically rebuild The Black Square data from one Ladder snapshot."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

MONTHS = ("2026-10", "2026-11", "2026-12")
FATALITY_FILE = "fatality-register-current-2026-12-12.json"
INVENTORY_FILE = "source-inventory-v1.3.jsonl"


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def read_json(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), git_blob_sha(raw)


def read_inventory(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    return rows, git_blob_sha(raw)


def transform_observation(record: dict, month: str) -> dict:
    return {
        "id": record["observation_id"],
        "entry": record["entry_id"],
        "so": record["source_order"],
        "cls": record["primary_entry_class"],
        "sectors": record["sector_ids"],
        "asset": record.get("asset_type_id"),
        "role": record["observation_role"],
        "geo": record["geography_text"],
        "ev": record["evidence_text"],
        "urls": record["source_urls"],
        "attr": record.get("attribution"),
        "notes": record.get("notes"),
        "review": record["review_status"],
        "qc": record["qc_status"],
        "sourceMonth": month,
    }


def transform_incident(record: dict) -> dict:
    location = record["location"]
    return {
        "id": record["incident_id"],
        "date": record["incident_date"],
        "settle": location.get("settlement"),
        "district": location.get("district"),
        "region": location.get("region"),
        "country": location.get("country"),
        "desc": record["incident_description"],
        "deaths": record["documented_deaths"],
        "scope": record["scope_classification"],
        "evid": record["evidence_classification"],
        "verified": record.get("last_verified_date"),
        "pm": record.get("current_public_minimum_status"),
        "src": [
            {"pub": source["publisher"], "type": source["source_type"], "url": source["url"]}
            for source in record.get("sources", [])
        ],
    }


def build_data(ladder_dir: Path, ladder_commit: str, register_commit: str) -> dict:
    export_dir = ladder_dir / "data" / "exports" / "ladder"
    inventory_path = ladder_dir / "data" / "inventory" / INVENTORY_FILE
    inventory, inventory_sha = read_inventory(inventory_path)
    inventory_by_id = {row["entry_id"]: row for row in inventory}
    if len(inventory_by_id) != len(inventory):
        raise ValueError("Source inventory contains duplicate entry_id values")

    monthly = []
    monthly_blobs = []
    for month in MONTHS:
        filename = f"sector-asset-observations-{month}.json"
        feed, blob_sha = read_json(export_dir / filename)
        if feed.get("month") != month:
            raise ValueError(f"{filename}: month field does not match filename")
        if feed["source_snapshot"].get("inventory_blob_sha") != inventory_sha:
            raise ValueError(f"{filename}: source inventory blob SHA does not match")
        monthly.append(feed)
        monthly_blobs.append((filename, blob_sha))

    fatality_path = export_dir / FATALITY_FILE
    fatality, fatality_sha = read_json(fatality_path)
    if fatality["source_snapshot"].get("file_blob_sha") is None:
        raise ValueError("Fatality feed does not identify the canonical ledger blob SHA")

    observations = [
        transform_observation(record, feed["month"])
        for feed in monthly
        for record in feed["records"]
    ]
    incidents = [transform_incident(record) for record in fatality["records"]]

    observation_ids = [row["id"] for row in observations]
    incident_ids = [row["id"] for row in incidents]
    if len(set(observation_ids)) != len(observation_ids):
        raise ValueError("Duplicate observation IDs")
    if len(set(incident_ids)) != len(incident_ids):
        raise ValueError("Duplicate incident IDs")

    for observation in observations:
        inventory_row = inventory_by_id.get(observation["entry"])
        if inventory_row is None:
            raise ValueError(f"Observation entry missing from source inventory: {observation['entry']}")
        if int(inventory_row["source_order"]) != int(observation["so"]):
            raise ValueError(f"Source-order mismatch for {observation['id']}")

    ledger_total = sum(row["deaths"] for row in incidents)
    if ledger_total != fatality["measures"]["current_ledger_toll"]:
        raise ValueError("Incident death sum does not match current_ledger_toll")
    if ledger_total != fatality["source_snapshot"]["documented_deaths"]:
        raise ValueError("Incident death sum does not match source snapshot")
    if len(incidents) != fatality["source_snapshot"]["incident_count"]:
        raise ValueError("Incident count does not match source snapshot")

    scope = fatality["scope_summary"]["documented_deaths_by_scope"]
    if sum(scope.values()) != ledger_total:
        raise ValueError("Scope totals do not reconcile to the ledger total")
    public_minimum = fatality["measures"]["public_minimum"]
    if public_minimum != fatality["public_minimum_accounting"]["value"]:
        raise ValueError("Public minimum measures do not agree")

    page = next(
        item for item in monthly[-1]["source_snapshot"]["source_pages"]
        if item["path"] == "articles/critical-infrastructure-damage.html"
    )
    source = fatality["source_snapshot"]
    snapshot = {
        "reporting_date": fatality["generated_on"],
        "chronology": {
            "repository": source["repository"],
            "branch": source["branch"],
            "commit": source["commit"],
            "path": "articles/critical-infrastructure-damage.html",
            "blob_sha": page["blob_sha"],
        },
        "fatality_register": {
            "repository": source["repository"],
            "branch": source["branch"],
            "commit": source["commit"],
            "path": source["file_path"],
            "blob_sha": source["file_blob_sha"],
            "incident_count": source["incident_count"],
            "documented_deaths": source["documented_deaths"],
        },
        "structured_register": {
            "repository": "abdymok/ukraine-war-register",
            "branch": "main",
            "commit": register_commit,
            "source_inventory": {
                "path": f"data/inventory/{INVENTORY_FILE}",
                "version": "v1.3",
                "blob_sha": inventory_sha,
                "entry_count": len(inventory),
            },
            "observation_sources": [
                {
                    "month": feed["month"],
                    "commit": feed["source_snapshot"]["observation_commit"],
                    "path": feed["source_snapshot"]["observation_path"],
                    "blob_sha": feed["source_snapshot"]["observation_blob_sha"],
                }
                for feed in monthly
            ],
        },
        "ladder": {
            "repository": "abdymok/the-ladder",
            "branch": "main",
            "commit": ladder_commit,
            "feeds": [
                {
                    "path": f"data/exports/ladder/{filename}",
                    "blob_sha": blob_sha,
                    "dataset_version": feed["dataset_version"],
                }
                for feed, (filename, blob_sha) in zip(monthly, monthly_blobs)
            ] + [{
                "path": f"data/exports/ladder/{FATALITY_FILE}",
                "blob_sha": fatality_sha,
                "dataset_version": fatality["dataset_version"],
            }],
        },
    }

    meta = [
        f'{feed["dataset_id"]} {feed["dataset_version"]}'
        for feed in monthly
    ]
    meta.extend([
        f'{fatality["dataset_id"]} {fatality["dataset_version"]} generated {fatality["generated_on"]}',
        f"{INVENTORY_FILE} v1.3 blob {inventory_sha}",
    ])
    return {
        "obs": observations,
        "inc": incidents,
        "meas": {
            "ledger": ledger_total,
            "pm": public_minimum,
            "pmAsOf": fatality["measures"]["public_minimum_as_of"],
            "scope": scope,
        },
        "meta": meta,
        "sourceBlobSHAs": [blob for _, blob in monthly_blobs] + [fatality_sha, inventory_sha],
        "snapshot": snapshot,
    }


def render_html(index_path: Path, data: dict) -> str:
    html = index_path.read_text(encoding="utf-8")
    marker = "const DATA="
    marker_pos = html.find(marker)
    if marker_pos < 0:
        raise ValueError("Could not find const DATA declaration")
    data_start = marker_pos + len(marker)
    old_data, data_end = json.JSONDecoder().raw_decode(html, data_start)
    del old_data

    total = len(data["obs"]) + data["meas"]["ledger"]
    observations = len(data["obs"])
    deaths = data["meas"]["ledger"]
    description = (
        f"An artwork of {total:,} selectable marks. Black marks are source observations "
        f"from an infrastructure chronology; red marks are {deaths:,} deaths in a working "
        "ledger. Positions are shuffled. The seed in the URL preserves this arrangement."
    )
    og_description = (
        f"{total:,} selectable marks: {observations:,} source observations and "
        f"{deaths:,} documented deaths. Positions are shuffled. The seed in the URL "
        "preserves this arrangement."
    )
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = html[:marker_pos] + marker + encoded + ";" + html[data_end + 1:]
    html, count = re.subn(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{description}">',
        html,
        count=1,
    )
    if count != 1:
        raise ValueError("Could not update description metadata")
    html, count = re.subn(
        r'<meta property="og:description" content="[^"]*">',
        f'<meta property="og:description" content="{og_description}">',
        html,
        count=1,
    )
    if count != 1:
        raise ValueError("Could not update Open Graph description")
    html, count = re.subn(
        r"const TOTAL=\d+,OBS=\d+,UNITS=\d+;",
        f"const TOTAL={total},OBS={observations},UNITS={deaths};",
        html,
        count=1,
    )
    if count != 1:
        raise ValueError("Could not update mark-count constants")
    html, count = re.subn(
        r"if\(O\.length!==OBS\|\|I\.length!==\d+\)",
        f"if(O.length!==OBS||I.length!=={len(data['inc'])})",
        html,
        count=1,
    )
    if count != 1:
        raise ValueError("Could not update incident-count sanity check")
    return html


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ladder-dir", type=Path, required=True)
    parser.add_argument("--ladder-commit", required=True)
    parser.add_argument("--register-commit", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    index_path = root / "index.html"
    data = build_data(args.ladder_dir, args.ladder_commit, args.register_commit)
    expected = render_html(index_path, data)
    if args.write:
        index_path.write_text(expected, encoding="utf-8")
        print("Black Square data written.")
    elif expected == index_path.read_text(encoding="utf-8"):
        print("Black Square snapshot check passed.")
    else:
        actual = index_path.read_text(encoding="utf-8")
        diff = difflib.unified_diff(
            actual.splitlines(), expected.splitlines(),
            fromfile="index.html", tofile="generated index.html", n=2,
        )
        print("\n".join(list(diff)[:80]))
        print("Black Square snapshot check failed.", file=sys.stderr)
        return 1

    print(
        f"Observations: {len(data['obs'])}; incidents: {len(data['inc'])}; "
        f"ledger deaths: {data['meas']['ledger']}; public minimum: {data['meas']['pm']}; "
        f"marks: {len(data['obs']) + data['meas']['ledger']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
