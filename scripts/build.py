#!/usr/bin/env python3
"""Deterministically rebuild The Black Square DATA object from The Ladder's pinned feeds."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data-source-manifest.json"
DEFAULT_HTML = ROOT / "index.html"


def fail(message: str) -> None:
    raise ValueError(message)


def git_blob_sha(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def read_json(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = path.read_bytes()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {path}: {exc}")
    if not isinstance(value, dict):
        fail(f"Expected a JSON object in {path}")
    return value, raw


def read_jsonl(path: Path) -> tuple[list[dict[str, Any]], bytes]:
    raw = path.read_bytes()
    try:
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"Invalid JSONL in {path}: {exc}")
    if not all(isinstance(row, dict) for row in rows):
        fail(f"Expected JSON objects in {path}")
    return rows, raw


def check_once(pattern: str, replacement: str, text: str, label: str) -> str:
    updated, count = re.subn(pattern, replacement, text, count=1)
    if count != 1:
        fail(f"Expected exactly one {label} in index.html; found {count}")
    return updated


PUBLIC_NOTE_BLOCKLIST = (
    re.compile(r"^\s*(?:do not|don't|keep|retain|preserve|use|avoid|recheck|classify|assign|record|treat)\b", re.I),
    re.compile(r"\b(?:independent\s+(?:10%\s+)?(?:qc|quality|sample)|qc\s+(?:sample|audit)|quality-control\s+sample)\b", re.I),
    re.compile(r"\b(?:seed\s+\d+|closeout\b|pinned source\b|source entry\b)", re.I),
    re.compile(r"`|obs-\d{4}-\d{2}-\d{2}", re.I),
    re.compile(r"\bnot a second\b", re.I),
    re.compile(r"\b(?:do not create|don't create|cross-link(?:ed)?|independently audited|routine record approved|source order\s+\d+|replaces the generic)\b", re.I),
    re.compile(r"\bno second\b", re.I),
    re.compile(r"\bdo not (?:count|create|infer|treat|mark|record|include|map|identify|classify|merge|add)\b", re.I),
    re.compile(r"\b(?:retain in review|preserve as)\b", re.I),
)


def public_note(value: Any) -> str | None:
    """Remove internal cataloguing, record-linkage and QC instructions before publication."""
    if not value:
        return None
    sentences = re.split(r"(?<=[.!?])\s+", str(value).strip())
    public = [
        sentence.strip()
        for sentence in sentences
        if sentence.strip() and not any(pattern.search(sentence) for pattern in PUBLIC_NOTE_BLOCKLIST)
    ]
    return " ".join(public) or None


def compact_observation(record: dict[str, Any], month: str) -> dict[str, Any]:
    return {
        "id": record["observation_id"],
        "entry": record["entry_id"],
        "so": record["source_order"],
        "cls": record["primary_entry_class"],
        "sectors": record["sector_ids"],
        "asset": record["asset_type_id"],
        "role": record["observation_role"],
        "geo": record["geography_text"],
        "ev": record["evidence_text"],
        "urls": record["source_urls"],
        "attr": record["attribution"],
        "notes": public_note(record.get("notes")),
        "review": record["review_status"],
        "qc": record["qc_status"],
        "sourceMonth": month,
    }


def compact_incident(record: dict[str, Any]) -> dict[str, Any]:
    location = record.get("location") or {}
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
            {"pub": source.get("publisher"), "type": source.get("source_type"), "url": source.get("url")}
            for source in record.get("sources", [])
        ],
    }


def validate_unique(values: list[str], label: str) -> None:
    if len(values) != len(set(values)):
        fail(f"Duplicate {label} identifiers")


def validate_counts(observations: list[dict[str, Any]], incidents: list[dict[str, Any]],
                    fatality: dict[str, Any], manifest: dict[str, Any]) -> None:
    expected = manifest["expected"]
    if len(observations) != expected["observations"]:
        fail(f"Observation count {len(observations)} != {expected['observations']}")
    if len(incidents) != expected["incidents"]:
        fail(f"Incident count {len(incidents)} != {expected['incidents']}")
    approved = sum(row["review"] == "approved" for row in observations)
    review = sum(row["review"] == "review" for row in observations)
    if approved != expected["approved_observations"] or review != expected["review_observations"]:
        fail(f"Observation review split mismatch: approved={approved}, review={review}")
    deaths = sum(int(row["deaths"]) for row in incidents)
    if deaths != expected["documented_deaths"]:
        fail(f"Documented-death total {deaths} != {expected['documented_deaths']}")
    if deaths != fatality["measures"]["current_ledger_toll"]:
        fail("Incident sum disagrees with the fatality feed's current ledger toll")
    if deaths != fatality["measures"]["accepted_incident_contribution"]:
        fail("Incident sum disagrees with accepted incident contributions")
    if fatality["measures"]["public_minimum"] != expected["public_minimum"]:
        fail("Public minimum disagrees with the frozen manifest")
    if fatality["measures"]["public_minimum_as_of"] != expected["public_minimum_as_of"]:
        fail("Public-minimum cutoff disagrees with the frozen manifest")
    scope = fatality["scope_summary"]["documented_deaths_by_scope"]
    if scope != expected["scope_deaths"] or sum(scope.values()) != deaths:
        fail("Scope breakdown does not reconcile to documented deaths")
    if len(observations) + deaths != expected["total_marks"]:
        fail("Total mark count does not reconcile")


def load_inputs(ladder_root: Path, manifest: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    if not ladder_root.exists():
        fail(f"Ladder input directory does not exist: {ladder_root}")
    git_dir = ladder_root / ".git"
    if not git_dir.exists():
        fail("Ladder input must be a Git checkout so its pinned commit can be verified")
    result = subprocess.run(
        ["git", "-C", str(ladder_root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    actual_commit = result.stdout.strip()
    if actual_commit != manifest["ladder_commit"]:
        fail(f"Ladder checkout {actual_commit} != pinned commit {manifest['ladder_commit']}")

    inventory_spec = manifest["inventory"]
    inventory_path = ladder_root / inventory_spec["path"]
    inventory, inventory_raw = read_jsonl(inventory_path)
    inventory_sha = git_blob_sha(inventory_raw)
    if inventory_sha != inventory_spec["blob_sha"]:
        fail(f"Source inventory blob SHA mismatch: {inventory_sha}")
    if len(inventory) != inventory_spec["records"]:
        fail("Source inventory record count mismatch")
    inventory_ids = [row["entry_id"] for row in inventory]
    validate_unique(inventory_ids, "source-inventory entry")
    inventory_id_set = set(inventory_ids)

    observations: list[dict[str, Any]] = []
    source_meta: list[str] = []
    source_shas: list[str] = []
    source_details: list[dict[str, Any]] = []
    for spec in manifest["observation_feeds"]:
        path = ladder_root / spec["path"]
        feed, raw = read_json(path)
        actual_sha = git_blob_sha(raw)
        if actual_sha != spec["blob_sha"]:
            fail(f"Feed blob SHA mismatch for {spec['path']}: {actual_sha}")
        if feed.get("dataset_id") != spec["dataset_id"] or feed.get("dataset_version") != spec["dataset_version"]:
            fail(f"Dataset identity/version mismatch for {spec['path']}")
        snapshot = feed.get("source_snapshot", {})
        if snapshot.get("inventory_blob_sha") != inventory_sha or snapshot.get("inventory_version") != inventory_spec["version"]:
            fail(f"Inventory provenance mismatch in {spec['path']}")
        if snapshot.get("chronology_commit") != spec["chronology_commit"]:
            fail(f"Chronology source commit mismatch in {spec['path']}")
        if snapshot.get("observation_commit") != spec["observation_commit"]:
            fail(f"Observation source commit mismatch in {spec['path']}")
        records = feed.get("records", [])
        if len(records) != spec["count"]:
            fail(f"Observation feed count mismatch for {spec['path']}")
        month_rows = [compact_observation(row, spec["month"]) for row in records]
        observations.extend(month_rows)
        source_meta.append(f"{feed['dataset_id']} {feed['dataset_version']}")
        source_shas.append(actual_sha)
        source_details.append({
            "month": spec["month"], "path": spec["path"], "blob_sha": actual_sha,
            "chronology_commit": snapshot["chronology_commit"],
            "observation_commit": snapshot["observation_commit"],
        })

    missing_entries = sorted({row["entry"] for row in observations if row["entry"] not in inventory_id_set})
    if missing_entries:
        fail("Observation entries missing from source inventory: " + ", ".join(missing_entries[:10]))
    validate_unique([row["id"] for row in observations], "observation")

    fatality_spec = manifest["fatality_feed"]
    fatality_path = ladder_root / fatality_spec["path"]
    fatality, fatality_raw = read_json(fatality_path)
    fatality_sha = git_blob_sha(fatality_raw)
    if fatality_sha != fatality_spec["blob_sha"]:
        fail(f"Fatality feed blob SHA mismatch: {fatality_sha}")
    if fatality.get("dataset_id") != fatality_spec["dataset_id"] or fatality.get("dataset_version") != fatality_spec["dataset_version"]:
        fail("Fatality feed identity/version mismatch")
    snapshot = fatality.get("source_snapshot", {})
    canonical = manifest["canonical_register"]
    if (snapshot.get("repository") != canonical["repository"]
            or snapshot.get("branch") != canonical["branch"]
            or snapshot.get("commit") != canonical["commit"]
            or snapshot.get("file_path") != canonical["path"]
            or snapshot.get("file_blob_sha") != canonical["blob_sha"]):
        fail("Fatality feed does not reference the frozen canonical register")
    if snapshot.get("method_file_blob_sha") != canonical["method_blob_sha"]:
        fail("Fatality feed methodology blob SHA mismatch")
    if (fatality.get("measures", {}).get("public_minimum") != fatality_spec["public_minimum"]
            or fatality.get("measures", {}).get("public_minimum_as_of") != fatality_spec["public_minimum_as_of"]):
        fail("Fatality feed public-minimum values disagree with manifest")

    incidents = [compact_incident(row) for row in fatality.get("records", [])]
    validate_unique([row["id"] for row in incidents], "incident")
    validate_counts(observations, incidents, fatality, manifest)
    source_meta.append(f"{fatality['dataset_id']} {fatality['dataset_version']} generated {fatality['generated_on']}")
    source_shas.append(fatality_sha)

    data = {
        "obs": observations,
        "inc": incidents,
        "meas": {
            "ledger": fatality["measures"]["current_ledger_toll"],
            "pm": fatality["measures"]["public_minimum"],
            "pmAsOf": fatality["measures"]["public_minimum_as_of"],
            "scope": fatality["scope_summary"]["documented_deaths_by_scope"],
        },
        "meta": source_meta,
        "sourceBlobSHAs": source_shas,
        "sourceInventoryBlobSHA": inventory_sha,
        "provenance": {
            "snapshot_id": manifest["snapshot_id"],
            "publication_date": manifest["publication_date"],
            "ladder_repository": manifest["ladder_repository"],
            "ladder_commit": actual_commit,
            "canonical_register": {
                "repository": canonical["repository"], "branch": canonical["branch"],
                "commit": canonical["commit"], "path": canonical["path"],
                "blob_sha": canonical["blob_sha"], "method_blob_sha": canonical["method_blob_sha"],
            },
            "inventory": {
                "repository": inventory_spec["repository"], "path": inventory_spec["path"],
                "version": inventory_spec["version"], "blob_sha": inventory_sha,
                "records": len(inventory),
            },
            "observation_feeds": source_details,
            "fatality_feed": {
                "path": fatality_spec["path"], "dataset_id": fatality["dataset_id"],
                "dataset_version": fatality["dataset_version"], "blob_sha": fatality_sha,
            },
        },
    }
    return data, observations, fatality


def render_html(html: str, data: dict[str, Any]) -> str:
    marker = "const DATA="
    if html.count(marker) != 1:
        fail("Expected exactly one embedded DATA object")
    start = html.index(marker) + len(marker)
    delimiter = ";\n(()=>{"
    end = html.find(delimiter, start)
    if end < 0:
        fail("Could not find the end of the embedded DATA object")
    try:
        json.loads(html[start:end])
    except json.JSONDecodeError as exc:
        fail(f"Existing embedded DATA is not valid JSON: {exc}")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    updated = html[:start] + encoded + html[end:]

    total = data["obs"].__len__() + data["meas"]["ledger"]
    obs_count = len(data["obs"])
    units = data["meas"]["ledger"]
    incidents = len(data["inc"])
    fmt = lambda n: f"{n:,}"

    updated = check_once(
        r'content="An artwork of [0-9,]+ selectable marks\.',
        f'content="An artwork of {fmt(total)} selectable marks.', updated, "description count"
    )
    updated = check_once(
        r'content="[0-9,]+ selectable marks: [0-9,]+ source observations and [0-9,]+ documented deaths\.',
        f'content="{fmt(total)} selectable marks: {fmt(obs_count)} source observations and {fmt(units)} documented deaths.',
        updated, "social description counts"
    )
    updated = check_once(
        r'The Black Square needs JavaScript to show its [0-9,]+ marks\.',
        f'The Black Square needs JavaScript to show its {fmt(total)} marks.',
        updated, "noscript count"
    )
    updated = check_once(
        r'const TOTAL=[0-9,]+,OBS=[0-9,]+,UNITS=[0-9,]+(?:,INCIDENTS=[0-9,]+)?;',
        f'const TOTAL={total},OBS={obs_count},UNITS={units},INCIDENTS={incidents};',
        updated, "runtime count constants"
    )
    updated = check_once(
        r'if\(O\.length!==OBS\|\|I\.length!==(?:[0-9,]+|INCIDENTS)\)',
        'if(O.length!==OBS||I.length!==INCIDENTS)',
        updated, "runtime incident-count check"
    )
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ladder-root", type=Path, default=Path("../the-ladder"))
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    parser.add_argument("--check", action="store_true", help="fail if index.html is not the deterministic output")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    ladder_root = args.ladder_root.resolve()
    html_path = args.html.resolve()
    data, observations, fatality = load_inputs(ladder_root, manifest)
    original = html_path.read_text(encoding="utf-8")
    expected = render_html(original, data)

    if args.check:
        if original != expected:
            print("FAIL: index.html is not generated from the pinned Ladder inputs", file=sys.stderr)
            return 1
        print(
            f"PASS: {len(data['obs'])} observations + {data['meas']['ledger']} deaths "
            f"= {len(data['obs']) + data['meas']['ledger']} marks; "
            f"{len(data['inc'])} incidents; public minimum {data['meas']['pm']} "
            f"through {data['meas']['pmAsOf']}."
        )
        return 0

    html_path.write_text(expected, encoding="utf-8", newline="")
    print(
        f"Generated {html_path}: {len(data['obs'])} observations + {data['meas']['ledger']} deaths "
        f"= {len(data['obs']) + data['meas']['ledger']} marks."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
