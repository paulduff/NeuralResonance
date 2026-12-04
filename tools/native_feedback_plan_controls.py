"""Population-plan envelope controls; no model, body or neuronal execution."""
import json
import unittest
import native_active_feedback_analysis as a


class PopulationPlanControls(unittest.TestCase):
    def record(self, text='{"Bindings":[],"Version":"control"}'):
        return dict(canonicalJson=text, fingerprint=a.n.sha(text))

    def test_original_error_is_reproduced(self):
        with self.assertRaises(KeyError):
            a.checked(self.record())

    def test_declared_plan_envelope_is_read(self):
        self.assertEqual(a.checked_population_plan(self.record()), {'Bindings': [], 'Version': 'control'})

    def test_exact_unicode_and_escaped_bytes_are_hashed(self):
        text = json.dumps({'Bindings': [], 'Text': 'α🙂\\\n"'}, ensure_ascii=False)
        self.assertEqual(a.checked_population_plan(self.record(text)), json.loads(text))

    def test_tampered_canonical_text_is_rejected(self):
        record = self.record(); record['canonicalJson'] += ' '
        with self.assertRaises(ValueError): a.checked_population_plan(record)

    def test_wrong_digest_is_rejected(self):
        record = self.record(); record['fingerprint'] = '0' * 64
        with self.assertRaises(ValueError): a.checked_population_plan(record)

    def test_generic_sha_record_is_not_accepted_as_plan(self):
        record = self.record(); record['sha256'] = record.pop('fingerprint')
        with self.assertRaises(ValueError): a.checked_population_plan(record)

    def test_extra_or_missing_fields_are_rejected(self):
        for record in ({}, dict(self.record(), extra=True), {'canonicalJson': '{}'}):
            with self.subTest(record=record):
                with self.assertRaises(ValueError): a.checked_population_plan(record)

    def test_nonstring_fields_are_rejected(self):
        for key in ('canonicalJson', 'fingerprint'):
            for value in (None, 42, {}, []):
                record = self.record(); record[key] = value
                with self.subTest(key=key, value=value):
                    with self.assertRaises(ValueError): a.checked_population_plan(record)

    def test_duplicate_canonical_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            a.checked_population_plan(self.record('{"Bindings":[],"Bindings":[1]}'))

    def test_generic_packet_sha_contract_is_unchanged(self):
        record = self.record()
        self.assertEqual(a.checked({'canonicalJson': record['canonicalJson'], 'sha256': record['fingerprint']}),
                         {'Bindings': [], 'Version': 'control'})


if __name__ == '__main__':
    unittest.main()
