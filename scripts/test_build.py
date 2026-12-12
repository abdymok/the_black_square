import json
import unittest

from build import compact_incident, compact_observation, git_blob_sha, public_note, render_html, validate_counts


class BuildTests(unittest.TestCase):
    def test_git_blob_sha_empty_file(self):
        self.assertEqual(git_blob_sha(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_observation_mapping_preserves_review_and_sources(self):
        source = {
            "observation_id": "obs-1", "entry_id": "entry-1", "source_order": 7,
            "primary_entry_class": "incident", "sector_ids": ["energy"],
            "asset_type_id": "substation", "observation_role": "physically_damaged",
            "geography_text": "Kyiv", "evidence_text": "Damage reported",
            "source_urls": ["https://example.test/source"], "attribution": "Official source",
            "notes": "Review note", "review_status": "review", "qc_status": "not_sampled",
        }
        result = compact_observation(source, "2026-12")
        self.assertEqual(result["id"], "obs-1")
        self.assertEqual(result["entry"], "entry-1")
        self.assertEqual(result["review"], "review")
        self.assertEqual(result["sourceMonth"], "2026-12")
        self.assertEqual(result["urls"], ["https://example.test/source"])

    def test_public_note_removes_internal_cataloguing_and_qc_sentences(self):
        source = (
            "Two facilities are reported as an aggregate. "
            "Do not create two individually identified place or asset records from this wording. "
            "Independent 10% sample audit: evidence phrase and observation role rechecked against the pinned source entry. "
            "The source does not identify either facility below region level."
        )
        self.assertIsNone(public_note("Do not create a second record. Independent QC sample (seed 20261206): PASS."))
        self.assertEqual(
            public_note(source),
            "Two facilities are reported as an aggregate. The source does not identify either facility below region level."
        )
        self.assertIsNone(public_note("Do not create another record. Independent QC sample (seed 20261206): PASS."))
        self.assertIsNone(public_note("No identity match is established; do not count multiple plants."))
        self.assertIsNone(public_note("Possible address overlap remains unresolved; do not merge or count a second site."))
        self.assertIsNone(public_note("No address-level match is available; preserve as an attributed report."))

    def test_observation_mapping_publishes_sanitized_notes(self):
        source = {
            "observation_id": "obs-2", "entry_id": "entry-2", "source_order": 8,
            "primary_entry_class": "incident", "sector_ids": ["energy"],
            "asset_type_id": "substation", "observation_role": "reported_target",
            "geography_text": "Kyiv", "evidence_text": "A substation was hit",
            "source_urls": ["https://example.test/source"], "attribution": "Official source",
            "notes": "The source reports one substation. Do not infer a second facility.",
            "review_status": "approved", "qc_status": "not_sampled",
        }
        self.assertEqual(compact_observation(source, "2026-12")["notes"], "The source reports one substation.")

    def test_incident_mapping_preserves_status_and_sources(self):
        source = {
            "incident_id": "UA-1", "incident_date": "2026-12-11",
            "location": {"settlement": "Kyiv", "district": None, "region": "Kyiv"},
            "incident_description": "One person killed", "documented_deaths": 1,
            "scope_classification": "civilian", "evidence_classification": "official",
            "last_verified_date": "2026-12-12", "current_public_minimum_status": "included",
            "sources": [{"publisher": "Police", "source_type": "official", "url": "https://example.test/police"}],
        }
        result = compact_incident(source)
        self.assertEqual(result["deaths"], 1)
        self.assertEqual(result["pm"], "included")
        self.assertEqual(result["src"][0]["pub"], "Police")
        self.assertEqual(result["settle"], "Kyiv")

    def test_render_html_updates_counts_and_provenance(self):
        data = {
            "obs": [{"id": "o1"}], "inc": [{"id": "i1"}],
            "meas": {"ledger": 2, "pm": 1, "pmAsOf": "2026-12-12"},
            "meta": [], "sourceBlobSHAs": [], "sourceInventoryBlobSHA": "abc",
        }
        html = (
            '<meta name="description" content="An artwork of 1,825 selectable marks. Black marks">'
            '<meta property="og:description" content="1,825 selectable marks: 1,250 source observations and 575 documented deaths.">'
            '<noscript>The Black Square needs JavaScript to show its 1,825 marks.</noscript>'
            '<script>const DATA={"obs":[],"inc":[],"meas":{},"meta":[],"sourceBlobSHAs":[]};\n(()=>{'
            'const TOTAL=1825,OBS=1250,UNITS=575; if(O.length!==OBS||I.length!==247)</script>'
        )
        rendered = render_html(html, data)
        self.assertIn("An artwork of 3 selectable marks", rendered)
        self.assertIn("3 selectable marks: 1 source observations and 2 documented deaths", rendered)
        self.assertIn("show its 3 marks", rendered)
        self.assertIn("const TOTAL=3,OBS=1,UNITS=2,INCIDENTS=1;", rendered)
        self.assertIn("I.length!==INCIDENTS", rendered)
        self.assertIn('"sourceInventoryBlobSHA":"abc"', rendered)
        embedded = rendered.split("const DATA=", 1)[1].split(";\n(()=>{", 1)[0]
        self.assertEqual(json.loads(embedded)["obs"][0]["id"], "o1")
        self.assertEqual(render_html(rendered, data), rendered)

    def test_count_validation_rejects_mismatch(self):
        manifest = {"expected": {
            "observations": 1, "incidents": 1, "approved_observations": 1,
            "review_observations": 0, "documented_deaths": 2,
            "public_minimum": 1, "public_minimum_as_of": "2026-12-12",
            "total_marks": 3, "scope_deaths": {"civilian": 2},
        }}
        fatality = {"measures": {"current_ledger_toll": 2, "accepted_incident_contribution": 2,
                                 "public_minimum": 1, "public_minimum_as_of": "2026-12-12"},
                    "scope_summary": {"documented_deaths_by_scope": {"civilian": 2}}}
        obs = [{"id": "o1", "review": "approved"}]
        inc = [{"id": "i1", "deaths": 2}]
        validate_counts(obs, inc, fatality, manifest)
        with self.assertRaises(ValueError):
            validate_counts(obs, inc + [{"id": "i2", "deaths": 1}], fatality, manifest)


if __name__ == "__main__":
    unittest.main()
