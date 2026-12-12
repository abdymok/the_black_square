import unittest

from build import git_blob_sha, transform_incident, transform_observation


class BuildTransformTests(unittest.TestCase):
    def test_git_blob_sha_empty_blob(self):
        self.assertEqual(
            git_blob_sha(b""),
            "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
        )

    def test_observation_transform_preserves_provenance(self):
        source = {
            "observation_id": "obs-1",
            "entry_id": "entry-1",
            "source_order": 17,
            "primary_entry_class": "incident",
            "sector_ids": ["energy"],
            "asset_type_id": "substation",
            "observation_role": "physically_damaged",
            "geography_text": "Kyiv",
            "evidence_text": "A substation was damaged.",
            "source_urls": ["https://example.test/source"],
            "attribution": "Official source",
            "notes": "Do not infer a second asset.",
            "review_status": "approved",
            "qc_status": "not_sampled",
        }
        result = transform_observation(source, "2026-12")
        self.assertEqual(result["id"], "obs-1")
        self.assertEqual(result["entry"], "entry-1")
        self.assertEqual(result["so"], 17)
        self.assertEqual(result["sourceMonth"], "2026-12")
        self.assertEqual(result["urls"], source["source_urls"])
        self.assertEqual(result["notes"], source["notes"])

    def test_incident_transform_preserves_separate_measures(self):
        source = {
            "incident_id": "incident-1",
            "incident_date": "2026-12-11",
            "location": {
                "settlement": "Zaporizhia",
                "district": None,
                "region": "Zaporizhia region",
                "country": "Ukraine",
            },
            "incident_description": "A municipal bus was struck.",
            "documented_deaths": 20,
            "scope_classification": "civilian",
            "evidence_classification": "official_and_media",
            "last_verified_date": "2026-12-12",
            "current_public_minimum_status": "included",
            "sources": [{
                "publisher": "Regional administration",
                "source_type": "official_social_post",
                "url": "https://example.test/source",
            }],
        }
        result = transform_incident(source)
        self.assertEqual(result["id"], "incident-1")
        self.assertEqual(result["deaths"], 20)
        self.assertEqual(result["pm"], "included")
        self.assertEqual(result["src"][0]["pub"], "Regional administration")


if __name__ == "__main__":
    unittest.main()
