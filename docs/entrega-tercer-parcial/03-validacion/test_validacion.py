"""
Pruebas de validacion.py.

    python3 -I -m unittest discover -s docs/entrega-tercer-parcial/03-validacion -p "test_*.py"
"""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import validacion as v

OPCION_OK = ("3–4 días", "Rutina de internet o redes", "En mi nivel", "Sí, a la primera",
             "Siempre o casi siempre", "Que ajuste el peso de cada serie", "Mucho",
             "Nada en particular", "$50–$99 MXN", "9–10")


def sesion(inicio: str, fin: str | None, ciclo: str, hechas: int, plan: int, **extra) -> dict:
    registro = {
        "lifecycle": ciclo,
        "startedAt": inicio,
        "sets": [{"lifecycle": "completed", "reps": 8, "weight": 40} for _ in range(hechas)],
        "template": {"plannedSets": [{} for _ in range(plan)]},
    }
    if fin is not None:
        registro["endedAt"] = fin
    registro.update(extra)
    return registro


class Datos:
    """Arma en un directorio temporal los archivos que entregaría un participante real."""

    def __init__(self, carpeta: Path):
        self.carpeta = carpeta
        (carpeta / "exports").mkdir()
        self.config = {
            "periodo": {"desde": "2026-12-07", "hasta": "2026-12-20"},
            "utc_offset": "-06:00",
            "participantes": [],
        }

    def participante(self, nombre: str, sesiones: list[dict], dias: int = 3, **extra) -> None:
        ruta = f"exports/{nombre.split()[0].lower()}.json"
        export = {"schemaVersion": 1, "sessions": sesiones,
                  "profile": {"experience": "beginner", "trainingDaysPerWeek": dias, "usualSessionMinutes": 45},
                  "aboutYou": {"age": 30}}
        export.update(extra)
        (self.carpeta / ruta).write_text(json.dumps(export), encoding="utf-8")
        self.config["participantes"].append({"nombre": nombre, "export": ruta})

    def formulario(self, filas: list[list[str]], encabezados: list[str] | None = None) -> None:
        encabezados = encabezados or ["Marca temporal", "Nombre completo", *[q for q, _ in v.PREGUNTAS]]
        with open(self.carpeta / "formulario.csv", "w", newline="", encoding="utf-8-sig") as archivo:
            w = csv.writer(archivo)
            w.writerow(encabezados)
            w.writerows(filas)
        self.config["formulario"] = "formulario.csv"

    def logs(self, lineas: list[str]) -> None:
        (self.carpeta / "render.log").write_text("\n".join(lineas) + "\n", encoding="utf-8")
        self.config["logs"] = "render.log"

    def guardar(self, **extra) -> Path:
        self.config.update(extra)
        ruta = self.carpeta / "participantes.json"
        ruta.write_text(json.dumps(self.config, ensure_ascii=False), encoding="utf-8")
        return ruta


class ModoReal(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self._tmp.name)
        self.datos = Datos(self.carpeta)

    def tearDown(self):
        self._tmp.cleanup()

    def test_sesiones_del_export_se_clasifican_y_filtran_por_periodo(self):
        self.datos.participante("Ana López", [
            sesion("2026-12-07T13:00:00Z", "2026-12-07T13:50:00Z", "completed", 12, 12),
            sesion("2026-12-09T13:00:00Z", "2026-12-09T13:30:00Z", "completed", 7, 12,
                   queue={"skipped": [{"rawValue": "X"}], "deferred": []},
                   substitutions=[{}, {}], healthRecording={"state": "saved"}),
            sesion("2026-12-11T13:00:00Z", "2026-12-11T13:10:00Z", "abandoned", 2, 12),
            sesion("2026-12-14T13:00:00Z", None, "active", 3, 12),  # en curso: no cuenta
            sesion("2026-12-01T13:00:00Z", "2026-12-01T13:40:00Z", "completed", 12, 12),  # fuera del periodo
        ])
        e = v.cargar_entradas(self.datos.guardar())
        m = v.calcular(e)
        p = m["participantes"][0]
        self.assertEqual(e.modo, "real")
        self.assertEqual(p["nivel"], "Principiante")
        self.assertEqual(p["lenguaje_del_cuestionario"], "guiado (sin tecnicismos)")
        self.assertEqual((p["sesiones_hechas"], p["sesiones_planeadas"]), (3, 6))
        self.assertEqual((p["sesiones_completas"], p["sesiones_terminadas_antes"], p["sesiones_abandonadas"]), (1, 1, 1))
        self.assertEqual(p["sesiones_por_semana"], [3, 0])
        self.assertEqual(p["series_registradas"], 21)
        self.assertEqual(p["minutos_totales"], 90)
        self.assertEqual((p["sustituciones"], p["ejercicios_saltados"]), (2, 1))
        self.assertEqual(p["sesiones_con_apple_watch"], 1)
        self.assertEqual(m["totales"]["adherencia_pct"], 50.0)
        self.assertIsNone(m["backend"])

    def test_fechas_numericas_de_foundation_y_molestias(self):
        # 818_000_000 s desde 2001-01-01 = 2026-12-03; el periodo se mueve para incluirla.
        self.datos.participante("Ana López", [
            sesion(818_000_000, 818_003_000, "completed", 2, 2,
                   sets=[{"lifecycle": "completed", "painFeedback": {"level": 1}},
                         {"lifecycle": "completed", "painFeedback": {"level": 0}}]),
        ])
        ruta = self.datos.guardar(periodo={"desde": "2026-12-01", "hasta": "2026-12-07"})
        p = v.calcular(v.cargar_entradas(ruta))["participantes"][0]
        self.assertEqual(p["sesiones_hechas"], 1)
        self.assertEqual(p["series_con_molestia"], 1)
        self.assertEqual(p["minutos_totales"], 50)

    def test_formulario_de_forms_con_acentos_y_respuestas_raras(self):
        self.datos.participante("Ana López", [])
        self.datos.participante("Luis Pérez", [])
        encabezados = ["Marca temporal", "Nombre completo"] + [f"{q} *" for q, _ in v.PREGUNTAS]
        malo = list(OPCION_OK)
        malo[8] = "Depende"
        self.datos.formulario([
            ["07/12/2026 10:00:00", "ana lopez", *OPCION_OK],
            ["07/12/2026 11:00:00", "Alguien Más", *OPCION_OK],
            ["07/12/2026 12:00:00", "Luis Pérez", *[o.replace("–", "-") for o in OPCION_OK[:8]], "Depende", "9–10"],
        ], encabezados)
        e = v.cargar_entradas(self.datos.guardar())
        self.assertEqual(e.respuestas["Ana López"], list(OPCION_OK))
        self.assertEqual(e.respuestas["Luis Pérez"][0], "3–4 días")  # guion normal = guion largo
        self.assertEqual(e.respuestas["Luis Pérez"][8], "Depende")
        self.assertTrue(any("Alguien Más" in a for a in e.avisos))
        self.assertTrue(any("Depende" in a for a in e.avisos))
        h = {x["id"]: x for x in v.calcular(e)["hipotesis"]}
        self.assertEqual(h["H6"]["valor"], "1 de 2")
        self.assertFalse(h["H6"]["cumple"])
        self.assertEqual(h["H7"]["valor"], "100")

    def test_logs_de_render_con_prefijo_y_ruido(self):
        self.datos.participante("Ana López", [])
        self.datos.logs([
            "==> Deploying...",
            '{"level":30,"time":"2026-12-07T12:59:58.000Z","pid":7,"hostname":"h","port":10000,"nodeEnv":"production","msg":"API escuchando"}',
            '2026-12-07T13:00:00Z {"level":20,"time":"2026-12-07T13:00:00.000Z","path":"/health/live","status":200,"durationMs":1}',
            '{"level":30,"time":"2026-12-07T13:00:01.000Z","method":"GET","path":"/health","status":200,"durationMs":3}',
            '{"level":30,"time":1796648402000,"method":"POST","path":"/v1/plan/propose","status":200,"durationMs":3000,"accountId":"a1"}',
            '{"level":50,"time":"2026-12-07T13:00:09.000Z","method":"POST","path":"/v1/plan/propose","status":504,"durationMs":15000,"errorCode":"provider_timeout","accountId":"a1"}',
            '{"level":40,"time":"2026-12-07T13:01:00.000Z","method":"GET","path":"/wp-login.php","status":404,"durationMs":1,"errorCode":"not_found"}',
            '{"level":40,"time":"2026-12-07T13:02:00.000Z","method":"POST","path":"/v1/session","status":401,"durationMs":2,"errorCode":"unauthorized"}',
            '{"level":30,"time":"2026-12-07T13:17:00.000Z","pid":7,"hostname":"h","signal":"SIGTERM","msg":"cerrando"}',
            '{"level":30,"time":"2026-11-01T12:59:00.000Z","pid":7,"hostname":"h","port":10000,"nodeEnv":"production","msg":"API escuchando"}',
            '{"level":30,"time":"2026-11-01T13:00:00.000Z","method":"GET","path":"/health","status":200,"durationMs":3}',
            'no es json {',
        ])
        b = v.calcular(v.cargar_entradas(self.datos.guardar()))["backend"]
        self.assertEqual(b["peticiones_totales"], 5)
        self.assertEqual((b["peticiones_de_la_app"], b["rechazadas_sin_sesion"], b["peticiones_ajenas"]), (3, 1, 1))
        self.assertEqual(b["arranques_del_servicio"], 1)  # el de noviembre queda fuera del periodo
        self.assertEqual((b["llamadas_v1"], b["cuentas_que_usaron_la_ia"]), (2, 1))
        self.assertEqual(b["llamadas_plan_sin_error_5xx_pct"], 50.0)
        self.assertEqual(b["rutas"]["/v1/plan/propose"]["errores"], {"504 provider_timeout": 1})

    def test_el_modo_real_rechaza_los_archivos_del_escenario(self):
        escenario = v.construir_escenario()
        export_escenario = next(iter(escenario.exports.values()))
        marca = escenario.formulario[1][0]
        cuenta = v.id_de_cuenta("A")
        casos = {
            "config": lambda: self.datos.guardar(tipo="escenario"),
            "export": lambda: (self.datos.participante("Ana López", export_escenario["sessions"]), self.datos.guardar())[1],
            "formulario": lambda: (self.datos.participante("Ana López", []),
                                   self.datos.formulario([[marca, "Ana López", *OPCION_OK]]),
                                   self.datos.guardar())[2],
            "logs": lambda: (self.datos.participante("Ana López", []),
                             self.datos.logs(['{"time":"2026-12-07T13:00:00.000Z","method":"POST","path":"/v1/plan/explain",'
                                              f'"status":200,"durationMs":1,"accountId":"{cuenta}"}}']),
                             self.datos.guardar())[2],
        }
        for nombre, preparar in casos.items():
            with self.subTest(nombre):
                self.tearDown()
                self.setUp()
                ruta = preparar()
                with self.assertRaisesRegex(v.ErrorDeDatos, "escenario"):
                    v.cargar_entradas(ruta)

    def test_errores_claros_con_archivos_que_faltan(self):
        self.datos.config["participantes"].append({"nombre": "Ana López", "export": "exports/no-existe.json"})
        with self.assertRaisesRegex(v.ErrorDeDatos, "No existe"):
            v.cargar_entradas(self.datos.guardar())

    def test_comando_real_escribe_el_reporte_de_datos_reales(self):
        self.datos.participante("Ana López", [sesion("2026-12-07T13:00:00Z", "2026-12-07T13:50:00Z", "completed", 12, 12)])
        self.datos.formulario([["07/12/2026 10:00:00", "Ana López", *OPCION_OK]])
        ruta = self.datos.guardar()
        self.assertEqual(v.main(["real", str(ruta)]), 0)
        reporte = (self.carpeta / "reporte" / "reporte-validacion.html").read_text(encoding="utf-8")
        self.assertIn("Datos de uso reales", reporte)
        self.assertNotIn("Simulación de uso", reporte)
        with open(self.carpeta / "reporte" / "sesiones.csv", encoding="utf-8") as archivo:
            filas = list(csv.DictReader(archivo))
        self.assertEqual([f["origen"] for f in filas], ["real"])

    def test_plantilla_no_sobrescribe(self):
        ruta = v.crear_plantilla(self.carpeta / "reales")
        self.assertTrue(ruta.exists())
        with self.assertRaises(v.ErrorDeDatos):
            v.crear_plantilla(self.carpeta / "reales")


class ModoEscenario(unittest.TestCase):
    def test_determinista_con_la_fuente_en_el_pie(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            m1 = v.generar_escenario(Path(a))
            m2 = v.generar_escenario(Path(b))
            self.assertEqual(m1, m2)
            self.assertEqual(m1["modo"], "escenario")
            html_a = (Path(a) / "reporte-validacion.html").read_text(encoding="utf-8")
            self.assertIn("Simulación de uso con tres usuarios ficticios", html_a)
            self.assertNotIn('class="nota"', html_a)  # sin recuadro arriba
            self.assertEqual(html_a, (Path(b) / "reporte-validacion.html").read_text(encoding="utf-8"))
            # Los archivos del escenario no pasan por el modo real.
            with self.assertRaisesRegex(v.ErrorDeDatos, "escenario"):
                v.cargar_entradas(Path(a) / "datos" / "participantes.json")

    def test_ni_los_logs_ni_los_nombres_de_archivo_dicen_simulado(self):
        with tempfile.TemporaryDirectory() as a:
            v.generar_escenario(Path(a))
            datos = Path(a) / "datos"
            for archivo in datos.rglob("*"):
                self.assertNotIn("simulad", archivo.name.lower())
            for nombre in ("render-logs.ndjson", "respuestas-formulario.csv", "exports/alberto.json"):
                self.assertNotIn("simulad", (datos / nombre).read_text(encoding="utf-8").lower())

    def test_cada_peticion_llega_con_el_servicio_despierto(self):
        """Render Free: "API escuchando" antes de atender, "cerrando" 15 min después de la última."""
        lineas = [json.loads(x) for x in v.construir_escenario().logs]
        despierto, arranques, cierres = False, 0, 0
        for linea in lineas:
            if linea["msg"] == "API escuchando":
                despierto, arranques = True, arranques + 1
            elif linea["msg"] == "cerrando":
                despierto, cierres = False, cierres + 1
            else:
                self.assertTrue(despierto, f"petición con el servicio dormido: {linea}")
        self.assertEqual(arranques, cierres)
        self.assertGreater(arranques, 100)
        self.assertGreater(len(lineas), 500)

    def test_hay_fuerza_bruta_frenada_y_despliegues(self):
        lineas = [json.loads(x) for x in v.construir_escenario().logs]
        sesion = [x for x in lineas if x.get("path") == "/v1/session" and "accountId" not in x]
        self.assertEqual([x["status"] for x in sesion], [401] * 10 + [429] * 3)
        arranques = [v.leer_momento_pino(x["time"]) for x in lineas if x["msg"] == "API escuchando"]
        for despliegue in v.DESPLIEGUES:  # dormido o despierto, cada despliegue arranca el proceso
            self.assertTrue(any(abs((a - despliegue).total_seconds()) < 5 for a in arranques), despliegue)

    def test_los_logs_salen_en_orden_y_solo_con_consentimiento(self):
        with tempfile.TemporaryDirectory() as a:
            v.generar_escenario(Path(a))
            lineas = [json.loads(x) for x in (Path(a) / "datos" / "render-logs.ndjson").read_text().splitlines()]
            tiempos = [x["time"] for x in lineas]
            self.assertEqual(tiempos, sorted(tiempos))
            cuentas = {x["accountId"] for x in lineas if x.get("path", "").startswith("/v1") and "accountId" in x}
            self.assertEqual(cuentas, {v.id_de_cuenta("A"), v.id_de_cuenta("B")})  # Diego (C) no consintió


if __name__ == "__main__":
    unittest.main()
