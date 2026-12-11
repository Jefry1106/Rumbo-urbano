"""Pruebas de aceptación locales; no requieren Gemini ni acceso de red."""
import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import almacen
import agentes
import main


class FlujoMovilidadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.original_db = almacen.DB
        almacen.DB = os.path.join(cls.tmp.name, "test.sqlite3")
        almacen.iniciar()
        cls.client = TestClient(main.app)
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ.pop("GEMINI_MODEL", None)

    @classmethod
    def tearDownClass(cls):
        almacen.DB = cls.original_db
        cls.tmp.cleanup()

    def test_entrada_valida_y_respuesta_estructurada(self):
        r = self.client.post("/api/analyze", json={
            "subject": "Ruta a la universidad",
            "description": "Quiero ir desde Chapinero hasta el centro de Bogotá en bicicleta",
        })
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["analysis"]["category"], "Movilidad urbana")
        self.assertIn("recommendation", body["analysis"])
        self.assertIsInstance(body["traza"], list)
        self.assertGreater(body["id"], 0)
        historial = self.client.get("/api/reportes").json()
        self.assertTrue(any(caso["id"] == body["id"] for caso in historial))

    def test_datos_insuficientes_y_contradictorios_piden_aclaracion(self):
        insuficiente = self.client.post("/api/analyze", json={
            "subject": "Buscar recorrido",
            "description": "Necesito llegar a un lugar cercano",
        }).json()
        contradictorio = self.client.post("/api/analyze", json={
            "subject": "Modo de viaje",
            "description": "Quiero caminar pero necesito ir en carro desde Chapinero hasta el centro",
        }).json()
        self.assertTrue(insuficiente["analysis"]["needs_clarification"])
        self.assertTrue(contradictorio["analysis"]["needs_clarification"])

    def test_guardar_recomendacion_requiere_accion_y_persiste(self):
        caso = self.client.post("/api/analyze", json={
            "subject": "Ruta al hospital",
            "description": "Desde Chapinero hasta hospital San Ignacio caminando",
        }).json()
        guardado = self.client.post(f"/api/recomendaciones/{caso['id']}")
        self.assertEqual(guardado.status_code, 200)
        lista = self.client.get("/api/recomendaciones").json()
        self.assertEqual(lista[0]["reporte"], caso["id"])
        self.assertEqual(lista[0]["datos"]["subject"], "Ruta al hospital")

    def test_fallo_geografico_se_registra_en_traza(self):
        diagnostico = {
            "category": "Movilidad urbana", "priority": "Media", "summary": "Ruta solicitada",
            "needs_clarification": False, "clarifying_question": "", "origin": "Chapinero",
            "destination": "Centro de Bogotá", "profile": "walking", "service_type": "",
            "herramientas": ["geocodificacion", "ruta"],
        }
        recomendacion = {
            "recommendation": "No fue posible consultar el servicio.", "alternatives": [],
            "limitations": ["Servicio geográfico no disponible"], "proponer_guardado": True,
        }
        with patch.object(agentes, "generar", side_effect=[diagnostico, recomendacion]), \
             patch.object(agentes, "geocodificar", side_effect=ConnectionError("offline")):
            resultado = agentes.orquestar({"subject": "Ruta", "description": "Consulta de movilidad"})
        self.assertTrue(any(x.get("estado") == "error" for x in resultado["traza"]))
        self.assertNotIn("ruta", resultado["fuentes"])


if __name__ == "__main__":
    unittest.main()
