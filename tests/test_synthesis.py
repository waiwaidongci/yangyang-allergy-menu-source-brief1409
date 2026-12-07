"""Exercise extractive synthesis using persisted business records and explicit queries."""
from service.domain import synthesis
from tests.test_business_cycle import EvidenceCase


class SynthesisTests(EvidenceCase):
    def test_expected_citations_reference_exact_source_records(self):
        self.seed()
        result = self.search()
        published = {row["source"]: row for row in self.sample["import"]["rows"][:-1]}
        self.assertEqual(result["decision"], self.sample["first"])
        self.assertTrue(result["citations"])
        for reference in result["citations"]:
            source = published[reference["source"]]
            self.assertEqual(reference["revision"], source["revision"])
            self.assertEqual(reference["excerpt"], synthesis.validate(source["record"])["excerpt"])
            self.assertEqual(len(reference["fingerprint"]), 64)

    def test_domain_data_rejects_malformed_record(self):
        record = self.sample["import"]["rows"][-1]["record"]
        with self.assertRaises(ValueError):
            synthesis.validate(record)

    def test_pub_date_changes_proof_and_forces_domain_decision(self):
        self.seed()
        before = self.search()
        self.import_correction()
        staged = self.search()
        self.assertNotEqual(staged["catalog_generation"], before["catalog_generation"])
        self.assertEqual(staged["proof"], before["proof"])
        self.advance(20)
        corrected = self.search()
        self.assertEqual(corrected["decision"], self.sample["second"])
        self.assertNotEqual(corrected["proof"], before["proof"])

    def test_query_contract_rejects_unknown_context(self):
        data = self.sample["request"]["query"]
        with self.assertRaises(ValueError):
            synthesis.query(data | {"scope_override": "staff"})

    def test_corrections_trigger_decision_without_lexical_overlap(self):
        self.seed()
        values = self.search(words="anachronistic unmatched wording")
        self.assertEqual(values["decision"], self.sample["first"])
        self.import_correction()
        self.advance(20)
        self.assertEqual(self.search(words="anachronistic unmatched wording")["decision"], self.sample["second"])


class LotDeclarations(EvidenceCase):
    def test_similar_lot_cannot_reuse_label(self):
        self.seed()
        result = self.search(lot="L521B")
        self.assertEqual(result["decision"]["state"], "evidence_unavailable")
        self.assertEqual(result["citations"], [])

    def test_absent_declaration_is_unknown(self):
        self.seed()
        result = self.search(allergen="celery")
        self.assertFalse(result["decision"]["handoff"])
        self.assertEqual(result["decision"]["state"], "declaration_unknown")

    def test_exact_lot_label_overrides_broader_lot_file(self):
        self.seed()
        self.add_record("bulk-label", {"lots": ["L521A", "L521B"], "declarations": {"soy": "declared"}})
        result = self.search()
        self.assertEqual(result["decision"], self.sample["first"])
        self.assertNotIn("bulk-label", [row["source"] for row in result["citations"]])

    def test_kitchen_exception_blocks_even_consistent_declarations(self):
        self.seed()
        self.add_record("dry-store-incident", {"exception": True}, sample_index=1)
        result = self.search()
        self.assertEqual(result["decision"]["state"], "handling_exception")
        self.assertEqual([item["source"] for item in result["citations"]], ["dry-store-incident"])

    def test_matching_correction_remains_a_transcription(self):
        self.seed()
        self.add_record("label-confirmation", {"document": "supplier-correction"})
        result = self.search()
        self.assertTrue(result["decision"]["correction"])
        self.assertEqual(result["decision"]["classification"], "label-transcription-only")
        self.assertNotIn("reference-1", [row["source"] for row in result["citations"]])
