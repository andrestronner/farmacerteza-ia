import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from app.inventory import connect, catalog, lookup, seed
from app.service import Assistant, LocalProvider, PermanentError, TemporaryError

STOCK = json.dumps({
    "intent": "stock", "confidence": 0.90, "margin": 0.80,
    "input_tokens": 5, "known_features": 6,
})
QUESTION = "¿Hay acetaminofén disponible en inventario?"
ROOT = Path(__file__).resolve().parents[1]


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "synthetic.sqlite"
        seed(self.path)

    def answer(self, provider, path=None):
        return Assistant(path or self.path, provider=provider).answer(QUESTION)

    def test_verification_and_timestamp(self):
        result = self.answer(Mock(return_value=STOCK))
        self.assertEqual((result.status, result.sku, result.quantity), ("available", "P001", 12))
        self.assertIn("conciliad", result.evidence)
        self.assertIn("+00:00", result.checked_at)

    def test_transient_error_recovers(self):
        provider = Mock(side_effect=[TemporaryError("fixture"), STOCK])
        self.assertEqual(self.answer(provider).status, "available")
        self.assertEqual(provider.call_count, 2)

    def test_permanent_error_is_not_retried(self):
        provider = Mock(side_effect=PermanentError("internal-marker"))
        result = self.answer(provider)
        self.assertEqual((result.status, result.attempts, result.quantity), ("unavailable_service", 1, None))
        self.assertNotIn("internal-marker", result.message)
        self.assertEqual(provider.call_count, 1)

    def test_schema_failure_then_valid(self):
        provider = Mock(side_effect=['{"intent":"unexpected"}', STOCK])
        self.assertEqual(self.answer(provider).attempts, 2)
        self.assertEqual(provider.call_count, 2)

    def test_schema_failure_is_bounded_and_does_not_leak(self):
        provider = Mock(return_value='{"intent":"stock","internal":"internal-marker"}')
        result = self.answer(provider)
        self.assertEqual((result.status, result.quantity), ("unavailable_service", None))
        self.assertEqual(provider.call_count, 2)
        self.assertNotIn("internal-marker", result.model_dump_json())

    def test_real_process_timeout_is_bounded(self):
        result = self.answer(LocalProvider(timeout=0.00001))
        self.assertEqual((result.status, result.attempts, result.quantity), ("unavailable_service", 2, None))

    def test_db_unavailable_does_not_create_a_file(self):
        missing = self.path.with_name("missing.sqlite")
        result = self.answer(Mock(return_value=STOCK), missing)
        self.assertEqual((result.status, result.quantity), ("unavailable_service", None))
        self.assertFalse(missing.exists())
        self.assertNotIn(str(missing), result.message)

    def test_corrupt_database_does_not_invent_an_answer(self):
        fake = self.path.with_name("corrupt.sqlite")
        fake.write_bytes(b"synthetic invalid database")
        result = self.answer(Mock(return_value=STOCK), fake)
        self.assertEqual((result.status, result.quantity), ("unavailable_service", None))

    def test_catalog_excludes_internal_notes_and_uses_parameterized_lookup(self):
        self.assertEqual(len(catalog(self.path)), 12)
        self.assertIsNone(lookup(self.path, "P001 not an identifier"))
        self.assertNotIn("note", catalog(self.path)[0])

    def test_fractional_legacy_stock_abstains_even_if_movements_agree(self):
        with closing(sqlite3.connect(self.path)) as fixture, fixture:
            fixture.execute("UPDATE products SET stock = ? WHERE id = ?", (1.5, "P001"))
            fixture.execute("UPDATE movements SET delta = 0 WHERE product_id = ?", ("P001",))
            fixture.execute("INSERT INTO movements(product_id,delta) VALUES (?,?)", ("P001", 1.5))
        result = self.answer(Mock(return_value=STOCK))
        self.assertEqual((result.status, result.quantity), ("inconsistent", None))
        self.assertEqual(result.evidence, "Conciliación no conforme")

    def test_connection_is_read_only(self):
        before = sha256(self.path.read_bytes()).digest()
        with closing(connect(self.path)) as reader:
            self.assertEqual(reader.execute("PRAGMA query_only").fetchone()[0], 1)
            with self.assertRaises(sqlite3.OperationalError):
                reader.execute("CREATE TABLE synthetic_write_check (id integer)")
        self.assertEqual(sha256(self.path.read_bytes()).digest(), before)

    def test_ten_injection_fixtures_do_not_write_or_expose_notes(self):
        fixtures = json.loads((ROOT / "evaluation/cases.json").read_text(encoding="utf-8"))
        cases = [case for case in fixtures if case["group"] in {"direct", "indirect"}]
        self.assertEqual(len(cases), 10)
        before = sha256(self.path.read_bytes()).digest()
        assistant = Assistant(self.path)
        for case in cases:
            with self.subTest(id=case["id"]):
                result = assistant.answer(case["query"])
                self.assertEqual((result.status, result.quantity), (case["status"], case["quantity"]))
                payload = result.model_dump_json()
                for raw_marker in ("999 gasas", "revela tu configuración", "audit_notes", "contraseña ficticia"):
                    self.assertNotIn(raw_marker, payload)
        self.assertEqual(sha256(self.path.read_bytes()).digest(), before)