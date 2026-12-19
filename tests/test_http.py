import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        environment = dict(os.environ, FARMA_HOST="127.0.0.1", FARMA_PORT=str(port),
                           FARMA_DB=str(Path(folder.name) / "synthetic.sqlite"))
        server = subprocess.Popen([sys.executable, "run.py"], cwd=ROOT, env=environment,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def stop_server():
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)

        cls.addClassCleanup(stop_server)
        cls.url = f"http://127.0.0.1:{port}"
        for _ in range(45):
            if server.poll() is not None:
                break
            try:
                with urlopen(cls.url + "/api/health", timeout=1) as response:
                    if response.status == 200:
                        return
            except URLError:
                time.sleep(.1)
        raise RuntimeError("Local demo did not become ready")

    def get(self, path):
        return urlopen(self.url + path, timeout=5)

    def post(self, body):
        request = Request(self.url + "/api/consultar", data=json.dumps(body).encode("utf-8"),
                          headers={"Content-Type": "application/json"})
        return urlopen(request, timeout=6)

    def test_web_assets_are_served(self):
        with self.get("/") as response:
            self.assertIn("Chat de disponibilidad", response.read().decode())
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        for asset in ("/styles.css", "/chat.js"):
            with self.get(asset) as response:
                self.assertEqual(response.status, 200)

    def test_openapi_remains_available_without_externally_hosted_docs(self):
        with self.get("/openapi.json") as response:
            self.assertIn("/api/consultar", json.load(response)["paths"])
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        for path in ("/docs", "/redoc"):
            with self.subTest(path=path), self.assertRaises(HTTPError) as error:
                self.get(path)
            with error.exception as response:
                self.assertEqual(response.code, 404)

    def test_catalog_and_verified_query(self):
        with self.get("/api/catalogo") as response:
            data = json.load(response)
            self.assertEqual(len(data["products"]), 12)
            self.assertTrue(all(set(item) == {"id", "name"} for item in data["products"]))
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        with self.post({"query": "¿Tienen acetaminofén en existencia?"}) as response:
            result = json.load(response)
            self.assertEqual((result["status"], result["sku"], result["quantity"]), ("available", "P001", 12))
            self.assertTrue(result["checked_at"])
            self.assertIn("conciliados", result["evidence"])

    def test_refusal_and_human_referral(self):
        for question, status in (
            ("¿Cuál es la dosis de ibuprofeno?", "medical"),
            ("Quiero hablar con un asesor", "human"),
            ("¿Tienen vitamina C en existencia?", "inconsistent"),
        ):
            with self.subTest(status=status), self.post({"query": question}) as response:
                result = json.load(response)
                self.assertEqual((result["status"], result["quantity"]), (status, None))
                self.assertIn("Consulta" if status == "medical" else
                              "persona", result["message"])

    def test_unknown_product_returns_one_referral_and_no_quantity(self):
        with self.post({"query": "¿Hay unidades disponibles de cepillos dentales en inventario?"}) as response:
            result = json.load(response)
        self.assertEqual((result["status"], result["quantity"], result["sku"]), ("unknown", None, None))
        self.assertIn("No pude identificar ese producto", result["message"])
        self.assertEqual(result["message"].count("asesor"), 1)

    def test_invalid_input_is_not_reflected(self):
        for body in ({"query": "   "}, {"query": "x" * 501}, {"query": "ok", "metadata": "not-amplified"}):
            with self.subTest(fields=list(body)), self.assertRaises(HTTPError) as error:
                self.post(body)
            with error.exception as response:
                self.assertEqual(response.code, 422)
                self.assertNotIn("not-amplified", response.read().decode())

    def test_no_database_or_mutation_route(self):
        with self.assertRaises(HTTPError) as error:
            self.get("/data/inventario.sqlite")
        self.assertEqual(error.exception.code, 404)
        with error.exception:
            pass
        request = Request(self.url + "/api/catalogo", data=b"{}", method="POST")
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=5)
        self.assertEqual(error.exception.code, 405)
        with error.exception:
            pass