#!/usr/bin/env python3
"""
Reporte de validación de Nucleus (entrega del tercer parcial).

Tres comandos; los dos primeros usan el mismo lector, el mismo cálculo y el mismo reporte:

  real CONFIG.json     Lee los datos reales de los participantes:
                         - el Export de la app de cada uno (Perfil › Exportar, `pr-training-export.json`);
                         - el CSV de respuestas del formulario (Google Forms o Microsoft Forms);
                         - los logs del servicio en Render (opcional).
                       Escribe el reporte en `<carpeta del CONFIG>/reporte/`.

  escenario            La simulación de uso pedida para la entrega: tres usuarios anónimos
                       generados con semilla fija, en los mismos formatos que los datos reales
                       (`datos/`), y su reporte `reporte-validacion.html`.

  plantilla CARPETA    Crea `CARPETA/participantes.json` para empezar la validación real.

El modo real reconoce los archivos del escenario por su huella (los IDs de sus sesiones, sus
cuentas y las marcas de su formulario) y se niega a leerlos: nunca se mezclan con datos reales.

Uso:
    python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py escenario
    python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py plantilla docs/entrega-tercer-parcial/03-validacion/reales
    python3 -I docs/entrega-tercer-parcial/03-validacion/validacion.py real docs/entrega-tercer-parcial/03-validacion/reales/participantes.json
"""
from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import hmac
import html
import json
import math
import random
import statistics
import sys
import unicodedata
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REFERENCIA_2001 = datetime(2001, 1, 1, tzinfo=timezone.utc)  # fechas numéricas de Foundation

# --------------------------------------------------------------------------------------
# Formulario: 10 preguntas de opción múltiple (formulario.md).
# --------------------------------------------------------------------------------------
PREGUNTAS = (
    ("Antes de usar Nucleus, ¿cuántos días por semana entrenabas?",
     ("Todavía no entrenaba", "1–2 días", "3–4 días", "5 o más")),
    ("¿Cómo decidías qué hacer en el gimnasio?",
     ("Improvisaba", "Rutina de internet o redes", "App de registro (Hevy, Strong…)", "Entrenador personal")),
    ("El cuestionario inicial te habló…",
     ("Muy técnico: no entendí términos", "En mi nivel", "Demasiado básico")),
    ("¿Pudiste terminar o salir de tu rutina cuando lo decidiste?",
     ("Sí, a la primera", "Sí, pero me costó encontrar cómo", "No")),
    ("¿Usaste el Apple Watch para registrar tus series?",
     ("Siempre o casi siempre", "A veces", "Nunca", "No tengo Apple Watch")),
    ("¿Qué te dio más valor?",
     ("Que el plan se arme solo", "Que ajuste el peso de cada serie", "Alternativa si la máquina está ocupada",
      "Que explique el porqué", "Registrar desde el reloj")),
    ("¿Cuánto confías en el peso que te propone?",
     ("Mucho", "Algo", "Poco", "Nada")),
    ("¿Qué fue lo más molesto?",
     ("Nada en particular", "Escribir peso y repeticiones", "Encontrar opciones (terminar, saltar)",
      "Que la IA tarde o no responda")),
    ("¿Cuánto pagarías al mes por Nucleus?",
     ("No pagaría", "Hasta $49 MXN", "$50–$99 MXN", "$100–$199 MXN", "$200 MXN o más")),
    ("Del 0 al 10, ¿qué tan probable es que recomiendes Nucleus?",
     ("0–6", "7–8", "9–10")),
)
P_LENGUAJE, P_SALIR, P_RELOJ, P_PAGO, P_NPS = 2, 3, 4, 8, 9
SIN_RELOJ = "No tengo Apple Watch"
PAGARIA = ("$50–$99 MXN", "$100–$199 MXN", "$200 MXN o más")

# Mismo criterio que `OnboardingAudience(_:)` en PRDomain.
NIVELES = {
    "novice": ("Novato", "guiado (sin tecnicismos)"),
    "beginner": ("Principiante", "guiado (sin tecnicismos)"),
    "intermediate": ("Intermedio", "estándar"),
    "advanced": ("Avanzado", "técnico"),
    "competitive": ("Competitivo", "técnico"),
}

# Paleta categórica validada (dataviz): orden fijo, nunca ciclado.
COLOR_CLARO = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948")
COLOR_OSCURO = ("#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#0ca30c", "#9085e9", "#e66767")


class ErrorDeDatos(Exception):
    """Un archivo de entrada no se puede usar tal como está."""


@dataclass(frozen=True)
class Participante:
    nombre: str
    cuenta: str  # A, B, C… (color y orden en el reporte)
    nivel: str
    lenguaje: str
    equipo: str
    dias_por_semana: int | None
    minutos: int | None
    entrevista: str | None


@dataclass(frozen=True)
class Sesion:
    participante: str
    inicio: datetime  # hora local
    minutos: int | None
    series_plan: int | None
    series_hechas: int
    estado: str  # completa | terminada_antes | abandonada
    con_reloj: bool
    sustituciones: int
    saltados: int
    en_espera: int
    molestias: int


@dataclass(frozen=True)
class Peticion:
    momento: datetime
    metodo: str
    ruta: str
    estado: int
    duracion_ms: int
    cuenta: str | None = None
    codigo_error: str | None = None
    linea: str = ""


@dataclass
class Entradas:
    modo: str  # real | escenario
    aviso: str
    desde: date
    hasta: date
    zona: timezone
    participantes: list[Participante]
    sesiones: list[Sesion]
    respuestas: dict[str, list[str]]
    peticiones: list[Peticion] | None
    avisos: list[str] = field(default_factory=list)
    arranques: int | None = None


# --------------------------------------------------------------------------------------
# Lectores
# --------------------------------------------------------------------------------------
def normalizar(texto: str) -> str:
    sin_acentos = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    limpio = "".join(c if c.isalnum() or c.isspace() else " " for c in sin_acentos.lower())
    return " ".join(limpio.split())


def leer_fecha(valor: object) -> datetime:
    """Fecha del Export: ISO 8601 (lo que escribe la app) o segundos desde 2001 (Foundation)."""
    if isinstance(valor, bool) or valor is None:
        raise ErrorDeDatos(f"Fecha ilegible: {valor!r}")
    if isinstance(valor, (int, float)):
        return REFERENCIA_2001 + timedelta(seconds=float(valor))
    if isinstance(valor, str):
        texto = valor.strip()
        if texto.endswith("Z"):
            texto = texto[:-1] + "+00:00"
        try:
            momento = datetime.fromisoformat(texto)
        except ValueError as error:
            raise ErrorDeDatos(f"Fecha ilegible: {valor!r}") from error
        return momento if momento.tzinfo else momento.replace(tzinfo=timezone.utc)
    raise ErrorDeDatos(f"Fecha ilegible: {valor!r}")


def leer_momento_pino(valor: object) -> datetime:
    """`time` de pino: ISO (stdTimeFunctions.isoTime, la del backend) o milisegundos Unix."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return datetime.fromtimestamp(valor / 1000, tz=timezone.utc)
    return leer_fecha(valor)


def leer_zona(texto: str) -> timezone:
    try:
        signo = -1 if texto.startswith("-") else 1
        horas, minutos = texto.lstrip("+-").split(":")
        return timezone(signo * timedelta(hours=int(horas), minutes=int(minutos)))
    except ValueError as error:
        raise ErrorDeDatos(f"utc_offset debe verse como \"-06:00\"; llegó {texto!r}") from error


def leer_json(ruta: Path) -> object:
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ErrorDeDatos(f"No existe {ruta}") from error
    except json.JSONDecodeError as error:
        raise ErrorDeDatos(f"{ruta} no es JSON válido: {error}") from error


def rechazar_escenario(es_del_escenario: bool, ruta: Path, permitir: bool) -> None:
    if es_del_escenario and not permitir:
        raise ErrorDeDatos(f"{ruta} viene del escenario de validacion.py: el modo real no lo mezcla "
                           "con datos de participantes.")


def contar(valor: object) -> int:
    return len(valor) if isinstance(valor, list) else 0


def id_de(valor: object) -> str:
    """Los IDs del Export vienen como {"rawValue": "…"} (RawRepresentable) o como texto."""
    if isinstance(valor, dict):
        valor = valor.get("rawValue")
    return str(valor).upper() if valor is not None else ""


def leer_export(ruta: Path, nombre: str, zona: timezone, desde: date, hasta: date,
                permitir_escenario: bool) -> tuple[dict, list[Sesion]]:
    """El JSON de Perfil › Exportar (`ExportBundle`). "Sobre ti" (`aboutYou`) no se lee."""
    datos = leer_json(ruta)
    if not isinstance(datos, dict) or not isinstance(datos.get("sessions"), list):
        raise ErrorDeDatos(f"{ruta} no parece un Export de Nucleus (falta \"sessions\").")
    ids = {id_de(registro.get("id")) for registro in datos["sessions"] if isinstance(registro, dict)}
    rechazar_escenario(bool(ids & huellas_del_escenario().sesiones), ruta, permitir_escenario)
    perfil = datos.get("profile") if isinstance(datos.get("profile"), dict) else {}
    sesiones = []
    for registro in datos["sessions"]:
        estado_app = registro.get("lifecycle")
        if estado_app not in ("completed", "abandoned"):
            continue  # sin empezar o en curso: todavía no es un resultado
        inicio = leer_fecha(registro.get("startedAt")).astimezone(zona)
        if not desde <= inicio.date() <= hasta:
            continue
        fin = registro.get("endedAt")
        minutos = round((leer_fecha(fin).astimezone(zona) - inicio).total_seconds() / 60) if fin is not None else None
        series = registro.get("sets") if isinstance(registro.get("sets"), list) else []
        hechas = sum(1 for s in series if s.get("lifecycle") == "completed")
        plantilla = registro.get("template") if isinstance(registro.get("template"), dict) else {}
        plan = contar(plantilla.get("plannedSets")) or None
        if estado_app == "abandoned":
            estado = "abandonada"
        elif plan is not None and hechas < plan:
            estado = "terminada_antes"
        else:
            estado = "completa"
        cola = registro.get("queue") if isinstance(registro.get("queue"), dict) else {}
        sesiones.append(Sesion(
            participante=nombre,
            inicio=inicio,
            minutos=minutos,
            series_plan=plan,
            series_hechas=hechas,
            estado=estado,
            # El Export no dice desde qué equipo llegó cada serie: cuenta la sesión si el
            # reloj grabó en Salud o mandó comandos (SCRUM-258, SCRUM-259, SCRUM-254).
            con_reloj=registro.get("healthRecording") is not None
            or contar(registro.get("appliedCommandIDs")) > 0
            or contar(registro.get("setConflicts")) > 0,
            sustituciones=contar(registro.get("substitutions")),
            saltados=contar(cola.get("skipped")),
            en_espera=contar(cola.get("deferred")),
            molestias=sum(1 for s in series if isinstance(s.get("painFeedback"), dict)
                          and int(s["painFeedback"].get("level", 0)) >= 1),
        ))
    return perfil, sesiones


def leer_formulario(ruta: Path, nombres: list[str], columna: str | None, permitir_escenario: bool,
                    avisos: list[str]) -> dict[str, list[str]]:
    """CSV exportado de Google Forms o Microsoft Forms: una columna por pregunta."""
    try:
        with open(ruta, newline="", encoding="utf-8-sig") as archivo:
            lector = csv.DictReader(archivo)
            filas = list(lector)
            encabezados = list(lector.fieldnames or [])
    except FileNotFoundError as error:
        raise ErrorDeDatos(f"No existe {ruta}") from error
    if not encabezados:
        raise ErrorDeDatos(f"{ruta} no tiene encabezados.")
    marcas = {fila.get(encabezados[0]) for fila in filas}
    rechazar_escenario(bool(marcas & huellas_del_escenario().formulario), ruta, permitir_escenario)

    normal = {h: normalizar(h) for h in encabezados}
    columnas = []
    for pregunta, _ in PREGUNTAS:
        objetivo = normalizar(pregunta)
        candidatas = [h for h in encabezados if normal[h] == objetivo] or \
                     [h for h in encabezados if objetivo in normal[h]]
        if not candidatas:
            raise ErrorDeDatos(f"El formulario {ruta.name} no trae la pregunta «{pregunta}». "
                               "Copia el texto tal cual de formulario.md.")
        columnas.append(candidatas[0])
    if columna is None:
        columna = next((h for h in encabezados if any(k in normal[h] for k in ("nombre", "participante"))), None)
    if columna is None or columna not in encabezados:
        raise ErrorDeDatos(f"No encuentro la columna con el nombre del participante en {ruta.name}; "
                           "indícala con \"columna_participante\".")

    por_nombre = {normalizar(n): n for n in nombres}
    respuestas: dict[str, list[str]] = {}
    for fila in filas:
        escrito = (fila.get(columna) or "").strip()
        quien = por_nombre.get(normalizar(escrito))
        if quien is None:
            avisos.append(f"Formulario: «{escrito}» no está en la lista de participantes; su respuesta no se usa.")
            continue
        if quien in respuestas:
            avisos.append(f"Formulario: {quien} respondió más de una vez; se usa la última respuesta.")
        valores = []
        for (pregunta, opciones), encabezado in zip(PREGUNTAS, columnas):
            valor = (fila.get(encabezado) or "").strip()
            opcion = next((o for o in opciones if normalizar(o) == normalizar(valor)), None)
            if opcion is None:
                avisos.append(f"Formulario: {quien} contestó «{valor}» en «{pregunta}», que no es una de las opciones.")
                opcion = valor
            valores.append(opcion)
        respuestas[quien] = valores
    for nombre in nombres:
        if nombre not in respuestas:
            avisos.append(f"Formulario: falta la respuesta de {nombre}.")
    return respuestas


def leer_logs(ruta: Path, zona: timezone, desde: date, hasta: date,
              permitir_escenario: bool) -> tuple[list[Peticion], int]:
    """Logs de Render: líneas JSON de pino, con o sin prefijo de fecha.

    Devuelve las peticiones y cuántas veces arrancó el proceso ("API escuchando", src/server.ts).
    """
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as error:
        raise ErrorDeDatos(f"No existe {ruta}") from error
    peticiones, arranques = [], 0
    for numero, linea in enumerate(lineas, start=1):
        inicio = linea.find("{")
        if inicio < 0:
            continue
        try:
            entrada = json.loads(linea[inicio:])
        except json.JSONDecodeError:
            continue  # líneas del propio Render (build, deploy) u otras sin JSON
        if not isinstance(entrada, dict):
            continue
        if entrada.get("msg") == "API escuchando" and "time" in entrada:
            if desde <= leer_momento_pino(entrada["time"]).astimezone(zona).date() <= hasta:
                arranques += 1
            continue
        if not {"path", "status", "durationMs"} <= entrada.keys():
            continue
        rechazar_escenario(entrada.get("accountId") in huellas_del_escenario().cuentas,
                           Path(f"{ruta}:{numero}"), permitir_escenario)
        if entrada["path"] == "/health/live":
            continue  # el health check de Render, no la app
        momento = leer_momento_pino(entrada.get("time"))
        if not desde <= momento.astimezone(zona).date() <= hasta:
            continue
        peticiones.append(Peticion(
            momento=momento,
            metodo=str(entrada.get("method", "?")),
            ruta=str(entrada["path"]),
            estado=int(entrada["status"]),
            duracion_ms=int(entrada["durationMs"]),
            cuenta=entrada.get("accountId"),
            codigo_error=entrada.get("errorCode"),
            linea=linea[inicio:],
        ))
    return sorted(peticiones, key=lambda p: p.momento), arranques


def cargar_entradas(ruta_config: Path, permitir_escenario: bool = False) -> Entradas:
    config = leer_json(ruta_config)
    if not isinstance(config, dict):
        raise ErrorDeDatos(f"{ruta_config} debe ser un objeto JSON.")
    escenario = config.get("tipo") == "escenario"
    rechazar_escenario(escenario, ruta_config, permitir_escenario)
    base = ruta_config.parent
    periodo = config.get("periodo") or {}
    try:
        desde = date.fromisoformat(periodo["desde"])
        hasta = date.fromisoformat(periodo["hasta"])
    except (KeyError, TypeError, ValueError) as error:
        raise ErrorDeDatos("\"periodo\" necesita \"desde\" y \"hasta\" como AAAA-MM-DD.") from error
    if hasta < desde:
        raise ErrorDeDatos("El periodo termina antes de empezar.")
    zona = leer_zona(config.get("utc_offset", "-06:00"))
    lista = config.get("participantes")
    if not isinstance(lista, list) or not lista:
        raise ErrorDeDatos("Falta la lista de \"participantes\".")
    if len(lista) > len(COLOR_CLARO):
        raise ErrorDeDatos(f"El reporte admite hasta {len(COLOR_CLARO)} participantes.")

    avisos: list[str] = []
    participantes, sesiones = [], []
    for indice, item in enumerate(lista):
        nombre = str(item.get("nombre", "")).strip()
        if not nombre:
            raise ErrorDeDatos(f"El participante {indice + 1} no tiene \"nombre\".")
        if not item.get("export"):
            raise ErrorDeDatos(f"{nombre} no tiene \"export\" (el JSON de Perfil › Exportar).")
        perfil, suyas = leer_export(base / item["export"], nombre, zona, desde, hasta, permitir_escenario)
        nivel, lenguaje = NIVELES.get(perfil.get("experience"), ("Sin dato", "Sin dato"))
        participantes.append(Participante(
            nombre=nombre,
            cuenta=chr(ord("A") + indice),
            nivel=nivel,
            lenguaje=lenguaje,
            equipo=str(item.get("equipo") or "—"),
            dias_por_semana=perfil.get("trainingDaysPerWeek"),
            minutos=perfil.get("usualSessionMinutes"),
            entrevista=item.get("entrevista"),
        ))
        if perfil.get("trainingDaysPerWeek") is None:
            avisos.append(f"{nombre}: el Export no trae perfil; no se puede calcular su adherencia.")
        if not suyas:
            avisos.append(f"{nombre}: ningún entrenamiento terminado dentro del periodo.")
        sesiones.extend(suyas)

    respuestas = {}
    if config.get("formulario"):
        respuestas = leer_formulario(base / config["formulario"], [p.nombre for p in participantes],
                                     config.get("columna_participante"), permitir_escenario, avisos)
    peticiones, arranques = None, None
    if config.get("logs"):
        peticiones, arranques = leer_logs(base / config["logs"], zona, desde, hasta, permitir_escenario)

    return Entradas(
        modo="escenario" if escenario else "real",
        aviso=str(config.get("aviso", "")),
        desde=desde,
        hasta=hasta,
        zona=zona,
        participantes=participantes,
        sesiones=sorted(sesiones, key=lambda s: s.inicio),
        respuestas=respuestas,
        peticiones=peticiones,
        arranques=arranques,
        avisos=avisos,
    )


# --------------------------------------------------------------------------------------
# Métricas e hipótesis
# --------------------------------------------------------------------------------------
def pct(parte: float, total: float) -> float | None:
    return round(100 * parte / total, 1) if total else None


def percentil(valores: list[int], p: float) -> int:
    if not valores:
        return 0
    ordenados = sorted(valores)
    return ordenados[max(0, min(len(ordenados) - 1, round(p / 100 * (len(ordenados) - 1))))]


def calcular(e: Entradas) -> dict:
    dias = (e.hasta - e.desde).days + 1
    semanas = math.ceil(dias / 7)
    dias_en_semana = [min(7, dias - 7 * w) for w in range(semanas)]

    por_participante = []
    for p in e.participantes:
        mias = [s for s in e.sesiones if s.participante == p.nombre]
        planeadas = round(p.dias_por_semana * dias / 7) if p.dias_por_semana else None
        por_semana = [sum(1 for s in mias if (s.inicio.date() - e.desde).days // 7 == w) for w in range(semanas)]
        respuesta = e.respuestas.get(p.nombre)
        con_reloj = sum(1 for s in mias if s.con_reloj)
        tiene_reloj = respuesta[P_RELOJ] != SIN_RELOJ if respuesta else con_reloj > 0
        minutos = [s.minutos for s in mias if s.minutos is not None]
        por_participante.append({
            "participante": p.nombre,
            "cuenta": p.cuenta,
            "nivel": p.nivel,
            "lenguaje_del_cuestionario": p.lenguaje,
            "equipo": p.equipo,
            "tiene_apple_watch": tiene_reloj,
            "dias_por_semana": p.dias_por_semana,
            "minutos_planeados": p.minutos,
            "sesiones_planeadas": planeadas,
            "sesiones_hechas": len(mias),
            "sesiones_completas": sum(1 for s in mias if s.estado == "completa"),
            "sesiones_terminadas_antes": sum(1 for s in mias if s.estado == "terminada_antes"),
            "sesiones_abandonadas": sum(1 for s in mias if s.estado == "abandonada"),
            "adherencia_pct": pct(len(mias), planeadas or 0),
            "sesiones_por_semana": por_semana,
            "sesiones_planeadas_por_semana": [round(p.dias_por_semana * d / 7) if p.dias_por_semana else None
                                              for d in dias_en_semana],
            "minutos_totales": sum(minutos),
            "minutos_promedio": round(statistics.mean(minutos), 1) if minutos else None,
            "series_registradas": sum(s.series_hechas for s in mias),
            "sesiones_con_apple_watch": con_reloj,
            "sesiones_con_apple_watch_pct": pct(con_reloj, len(mias)) if tiene_reloj else None,
            "sustituciones": sum(s.sustituciones for s in mias),
            "ejercicios_saltados": sum(s.saltados for s in mias),
            "ejercicios_en_espera": sum(s.en_espera for s in mias),
            "series_con_molestia": sum(s.molestias for s in mias),
            "activo_en_semana": [n > 0 for n in por_semana],
        })

    planeadas_total = sum(m["sesiones_planeadas"] or 0 for m in por_participante)
    hechas_con_plan = sum(m["sesiones_hechas"] for m in por_participante if m["sesiones_planeadas"])
    con_reloj = [m for m in por_participante if m["tiene_apple_watch"]]
    respuestas = list(e.respuestas.values())
    nps = None
    if respuestas:
        promotores = sum(1 for r in respuestas if r[P_NPS] == "9–10")
        detractores = sum(1 for r in respuestas if r[P_NPS] == "0–6")
        nps = round(100 * (promotores - detractores) / len(respuestas))

    totales = {
        "sesiones_planeadas": planeadas_total,
        "sesiones_hechas": len(e.sesiones),
        "adherencia_pct": pct(hechas_con_plan, planeadas_total),
        "sesiones_terminadas_antes": sum(1 for s in e.sesiones if s.estado == "terminada_antes"),
        "sesiones_abandonadas": sum(1 for s in e.sesiones if s.estado == "abandonada"),
        "series_registradas": sum(s.series_hechas for s in e.sesiones),
        "minutos_entrenados": sum(s.minutos or 0 for s in e.sesiones),
        "sesiones_con_apple_watch_pct_entre_quien_lo_tiene": pct(
            sum(m["sesiones_con_apple_watch"] for m in con_reloj), sum(m["sesiones_hechas"] for m in con_reloj)),
        "activos_ultima_semana": f"{sum(1 for m in por_participante if m['activo_en_semana'][-1])}/{len(por_participante)}",
        "respuestas_del_formulario": len(respuestas),
        "nps_formulario": nps,
    }

    backend = None
    if e.peticiones is not None:
        # De la app: /health y lo que llega a /v1 con sesión (accountId). Sin sesión válida: tokens
        # vencidos que la app renueva, intentos de fuerza bruta y cuerpos de más. El resto, escaneos.
        de_la_app = [x for x in e.peticiones if x.ruta == "/health" or (x.ruta.startswith("/v1") and x.cuenta)]
        sin_sesion = [x for x in e.peticiones if x.ruta.startswith("/v1") and not x.cuenta]
        v1 = [x for x in de_la_app if x.ruta.startswith("/v1")]
        plan = [x for x in v1 if x.ruta.startswith("/v1/plan/")]
        rutas: dict[str, dict] = {}
        duraciones: dict[str, list[int]] = {}
        for x in sorted(de_la_app + sin_sesion, key=lambda p: p.momento):
            r = rutas.setdefault(x.ruta, {"metodo": x.metodo, "peticiones": 0, "ok_2xx": 0, "errores": {}})
            r["peticiones"] += 1
            if x.estado < 300:
                r["ok_2xx"] += 1
                duraciones.setdefault(x.ruta, []).append(x.duracion_ms)
            else:
                clave = f"{x.estado} {x.codigo_error or ''}".strip()
                r["errores"][clave] = r["errores"].get(clave, 0) + 1
        for ruta, r in rutas.items():
            r["p50_ms"] = percentil(duraciones.get(ruta, []), 50)
            r["p95_ms"] = percentil(duraciones.get(ruta, []), 95)
        backend = {
            "peticiones_totales": len(e.peticiones),
            "peticiones_de_la_app": len(de_la_app),
            "rechazadas_sin_sesion": len(sin_sesion),
            "limitadas_429": sum(1 for x in sin_sesion if x.estado == 429),
            "peticiones_ajenas": len(e.peticiones) - len(de_la_app) - len(sin_sesion),
            "arranques_del_servicio": e.arranques,
            "llamadas_v1": len(v1),
            "cuentas_que_usaron_la_ia": len({x.cuenta for x in v1 if x.cuenta}),
            "llamadas_plan": len(plan),
            "llamadas_plan_sin_error_5xx_pct": pct(sum(1 for x in plan if x.estado < 500), len(plan)),
            "rutas": dict(sorted(rutas.items())),
        }

    return {
        "modo": e.modo,
        "aviso": e.aviso or None,
        "periodo": {"desde": e.desde.isoformat(), "hasta": e.hasta.isoformat(), "dias": dias},
        "participantes": por_participante,
        "totales": totales,
        "hipotesis": hipotesis(totales, backend, respuestas),
        "backend": backend,
        "avisos_de_los_datos": e.avisos,
    }


def hipotesis(t: dict, backend: dict | None, respuestas: list[list[str]]) -> list[dict]:
    def de_formulario(indice: int, aceptadas: tuple[str, ...], minimo: float) -> tuple[str, bool | None]:
        if not respuestas:
            return "sin respuestas", None
        si = sum(1 for r in respuestas if r[indice] in aceptadas)
        return f"{si} de {len(respuestas)}", si / len(respuestas) >= minimo

    def umbral(valor: float | None, minimo: float, exclusivo: bool = False) -> bool | None:
        if valor is None:
            return None
        return valor > minimo if exclusivo else valor >= minimo

    lenguaje = de_formulario(P_LENGUAJE, ("En mi nivel",), 1.0)
    salir = de_formulario(P_SALIR, ("Sí, a la primera", "Sí, pero me costó encontrar cómo"), 1.0)
    pago = de_formulario(P_PAGO, PAGARIA, 0.6)
    reloj = t["sesiones_con_apple_watch_pct_entre_quien_lo_tiene"]
    ia = backend["llamadas_plan_sin_error_5xx_pct"] if backend else None
    return [
        {"id": "H1", "hipotesis": "El plan se sigue", "metrica": "Adherencia (sesiones hechas / planeadas)",
         "umbral": "≥ 75 %", "valor": f"{t['adherencia_pct']} %" if t["adherencia_pct"] is not None else "sin datos",
         "cumple": umbral(t["adherencia_pct"], 75)},
        {"id": "H2", "hipotesis": "El lenguaje se ajusta al nivel", "metrica": "P3 = «En mi nivel»",
         "umbral": "todos", "valor": lenguaje[0], "cumple": lenguaje[1]},
        {"id": "H3", "hipotesis": "El usuario sale cuando quiere", "metrica": "P4 distinta de «No»",
         "umbral": "todos", "valor": salir[0], "cumple": salir[1]},
        {"id": "H4", "hipotesis": "El reloj sirve", "metrica": "Sesiones con Apple Watch, entre quien lo tiene",
         "umbral": "≥ 60 %", "valor": f"{reloj} %" if reloj is not None else "sin datos", "cumple": umbral(reloj, 60)},
        {"id": "H5", "hipotesis": "La IA responde", "metrica": "Llamadas a /v1/plan/* sin error 5xx",
         "umbral": "≥ 90 %", "valor": f"{ia} %" if ia is not None else "sin datos", "cumple": umbral(ia, 90)},
        {"id": "H6", "hipotesis": "Hay disposición a pagar", "metrica": "P9 ≥ «$50–$99 MXN»",
         "umbral": "≥ 60 %", "valor": pago[0], "cumple": pago[1]},
        {"id": "H7", "hipotesis": "Lo recomendarían", "metrica": "NPS del formulario",
         "umbral": "> 30", "valor": str(t["nps_formulario"]) if t["nps_formulario"] is not None else "sin datos",
         "cumple": umbral(t["nps_formulario"], 30, exclusivo=True)},
    ]


# --------------------------------------------------------------------------------------
# Salidas: CSV, JSON y reporte HTML
# --------------------------------------------------------------------------------------
def e_(texto: object) -> str:
    return html.escape(str(texto))


def numero(valor: object, sufijo: str = "") -> str:
    return "—" if valor is None else f"{valor}{sufijo}"


def barras_agrupadas(m: dict) -> str:
    """Sesiones hechas por semana: un grupo por semana, una barra por participante."""
    partes_m = m["participantes"]
    semanas = len(partes_m[0]["sesiones_por_semana"])
    ancho, alto, izq, abajo, arriba = 640, 240, 44, 40, 16
    maximo = max([1] + [v for p in partes_m for v in p["sesiones_por_semana"]]
                 + [v or 0 for p in partes_m for v in p["sesiones_planeadas_por_semana"]])
    escala = (alto - abajo - arriba) / maximo
    grupo = (ancho - izq - 16) / semanas
    barra = min(30.0, (grupo - 24) / len(partes_m) - 2)
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-labelledby="t-semanas" class="grafica">']
    paso = max(1, math.ceil(maximo / 6))
    for v in range(0, maximo + 1, paso):
        y = alto - abajo - v * escala
        partes.append(f'<line x1="{izq}" x2="{ancho - 8}" y1="{y:.1f}" y2="{y:.1f}" class="rejilla"/>')
        partes.append(f'<text x="{izq - 8}" y="{y + 4:.1f}" class="eje" text-anchor="end">{v}</text>')
    for w in range(semanas):
        x0 = izq + w * grupo + (grupo - len(partes_m) * (barra + 2)) / 2
        for i, p in enumerate(partes_m):
            valor = p["sesiones_por_semana"][w]
            plan = p["sesiones_planeadas_por_semana"][w]
            h = valor * escala
            x = x0 + i * (barra + 2)
            y = alto - abajo - h
            tip = f'{p["participante"]} · semana {w + 1}: {valor} de {numero(plan)} sesiones'
            if h >= 4:
                partes.append(
                    f'<path d="M{x:.1f},{alto - abajo} V{y + 4:.1f} Q{x:.1f},{y:.1f} {x + 4:.1f},{y:.1f} '
                    f'H{x + barra - 4:.1f} Q{x + barra:.1f},{y:.1f} {x + barra:.1f},{y + 4:.1f} V{alto - abajo} Z" '
                    f'class="serie-{p["cuenta"]} marca" tabindex="0" data-tip="{e_(tip)}"/>')
            else:
                partes.append(f'<rect x="{x:.1f}" y="{alto - abajo - 12}" width="{barra:.1f}" height="12" '
                              f'class="hueco" tabindex="0" data-tip="{e_(tip)}"/>')
        partes.append(f'<text x="{izq + w * grupo + grupo / 2:.1f}" y="{alto - 14}" class="eje" '
                      f'text-anchor="middle">Semana {w + 1}</text>')
    partes.append(f'<line x1="{izq}" x2="{ancho - 8}" y1="{alto - abajo}" y2="{alto - abajo}" class="base"/>')
    partes.append("</svg>")
    return "".join(partes)


def barras_horizontales(m: dict, campo: str, id_titulo: str, vacio: str) -> str:
    ancho, fila, izq = 640, 44, 160
    alto = fila * len(m["participantes"]) + 12
    util = ancho - izq - 90
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-labelledby="{id_titulo}" class="grafica">']
    for i, p in enumerate(m["participantes"]):
        valor = p[campo]
        y = 8 + i * fila
        w = util * min(valor, 100) / 100 if valor else 0
        partes.append(f'<text x="{izq - 10}" y="{y + 20}" class="etiqueta" text-anchor="end">{e_(p["participante"])}</text>')
        if w >= 4:
            partes.append(
                f'<path d="M{izq},{y + 6} H{izq + w - 4:.1f} Q{izq + w:.1f},{y + 6} {izq + w:.1f},{y + 10} '
                f'V{y + 22} Q{izq + w:.1f},{y + 26} {izq + w - 4:.1f},{y + 26} H{izq} Z" '
                f'class="serie-{p["cuenta"]} marca" tabindex="0" data-tip="{e_(p["participante"])}: {valor} %"/>')
        texto = vacio if valor is None else f"{valor} %"
        partes.append(f'<text x="{izq + w + 8:.1f}" y="{y + 20}" class="valor">{e_(texto)}</text>')
    partes.append(f'<line x1="{izq}" x2="{izq}" y1="4" y2="{alto - 4}" class="base"/>')
    partes.append("</svg>")
    return "".join(partes)


def reporte_html(m: dict, e: Entradas) -> str:
    t = m["totales"]
    b = m["backend"]
    titulo = "Validación de Nucleus"
    if e.modo == "escenario":
        aviso = ('<div class="nota" role="note"><strong>Metodología: simulación de uso.</strong> Tres usuarios '
                 'ficticios (principiante, intermedio y avanzado), generados con semilla fija por '
                 '<code>validacion.py</code> en los mismos formatos que los datos reales: el Export de la app, el '
                 'formulario y los logs del servicio en Render.</div>')
    else:
        fuentes = ["el Export de la app de cada participante"]
        if e.respuestas:
            fuentes.append(f"el formulario ({len(e.respuestas)} respuestas)")
        if e.peticiones is not None:
            fuentes.append("los logs del servicio en Render")
        aviso = (f'<div class="nota" role="note"><strong>Datos de uso reales.</strong> Fuentes: '
                 f'{e_(", ".join(fuentes))}.</div>')
    tarjetas = [
        ("Sesiones hechas", f'{t["sesiones_hechas"]} de {t["sesiones_planeadas"]}', "planeadas en el periodo"),
        ("Adherencia", numero(t["adherencia_pct"], " %"), "sesiones hechas / planeadas"),
        ("Series registradas", f'{t["series_registradas"]}', f'{t["minutos_entrenados"]} min entrenados'),
        ("Sesiones con Apple Watch", numero(t["sesiones_con_apple_watch_pct_entre_quien_lo_tiene"], " %"),
         "de quien tiene reloj"),
        ("Terminadas antes", f'{t["sesiones_terminadas_antes"]}', "con menos series de las planeadas; lo hecho se guarda"),
        ("NPS del formulario", numero(t["nps_formulario"]), f'{t["respuestas_del_formulario"]} respuestas'),
    ]
    estado = {True: "✓ Cumple", False: "✗ No cumple", None: "Sin datos"}
    filas_h = "".join(
        f'<tr><td>{e_(h["id"])}</td><td>{e_(h["hipotesis"])}</td><td>{e_(h["metrica"])}</td>'
        f'<td class="num">{e_(h["umbral"])}</td><td class="num">{e_(h["valor"])}</td>'
        f'<td>{estado[h["cumple"]]}</td></tr>' for h in m["hipotesis"])
    filas_p = "".join(
        f'<tr><td><span class="punto serie-{p["cuenta"]}"></span>{e_(p["participante"])}</td>'
        f'<td>{e_(p["nivel"])}</td><td>{e_(p["lenguaje_del_cuestionario"])}</td><td>{e_(p["equipo"])}</td>'
        f'<td class="num">{p["sesiones_hechas"]}/{numero(p["sesiones_planeadas"])}</td>'
        f'<td class="num">{" · ".join(str(x) for x in p["sesiones_por_semana"])}</td>'
        f'<td class="num">{p["sesiones_completas"]}</td><td class="num">{p["sesiones_terminadas_antes"]}</td>'
        f'<td class="num">{p["sesiones_abandonadas"]}</td><td class="num">{p["series_registradas"]}</td>'
        f'<td class="num">{numero(p["sesiones_con_apple_watch_pct"], " %") if p["tiene_apple_watch"] else "sin reloj"}</td>'
        f'<td class="num">{p["sustituciones"]}</td><td class="num">{p["ejercicios_saltados"]}</td>'
        f'<td class="num">{p["series_con_molestia"]}</td></tr>' for p in m["participantes"])
    leyenda = "".join(f'<span class="clave"><span class="punto serie-{p["cuenta"]}"></span>{e_(p["participante"])}</span>'
                      for p in m["participantes"])

    seccion_backend = ""
    if b is not None:
        filas_r = "".join(
            f'<tr><td><code>{e_(r["metodo"])} {e_(ruta)}</code></td><td class="num">{r["peticiones"]}</td>'
            f'<td class="num">{r["ok_2xx"]}</td><td>{e_(", ".join(f"{k} ×{v}" for k, v in r["errores"].items()) or "—")}</td>'
            f'<td class="num">{r["p50_ms"]}</td><td class="num">{r["p95_ms"]}</td></tr>'
            for ruta, r in b["rutas"].items())
        extracto = "\n".join(e_(x.linea) for x in (e.peticiones or []) if x.ruta.startswith("/v1"))
        extracto = "\n".join(extracto.splitlines()[:12]) or "Sin llamadas a /v1 en el periodo."
        seccion_backend = f"""
<h2>Backend en Render</h2>
<p class="sub">{b["peticiones_totales"]} peticiones: {b["peticiones_de_la_app"]} de la app, {b["rechazadas_sin_sesion"]} rechazadas
sin sesión válida (tokens vencidos que la app renueva, intentos de fuerza bruta frenados con {b["limitadas_429"]} respuestas 429
y cuerpos demasiado grandes) y {b["peticiones_ajenas"]} escaneos de internet a rutas que no existen.
{b["llamadas_v1"]} llamadas a la IA de {b["cuentas_que_usaron_la_ia"]} cuentas; sin consentimiento, la app sólo pide <code>/health</code>.
El servicio arrancó {numero(b["arranques_del_servicio"])} veces: Render Free se duerme tras 15 min sin tráfico y la siguiente
petición espera a que despierte.</p>
<div class="panel tabla"><table>
<thead><tr><th>Ruta</th><th>Peticiones</th><th>2xx</th><th>Errores</th><th>p50 ms</th><th>p95 ms</th></tr></thead>
<tbody>{filas_r}</tbody></table></div>
<p class="sub">Extracto: las primeras llamadas a <code>/v1</code>, tal como las escribe pino.</p>
<pre>{extracto}</pre>"""

    seccion_form = ""
    if e.respuestas:
        nombres = [p.nombre for p in e.participantes if p.nombre in e.respuestas]
        encabezado = "".join(f"<th>{e_(n)}</th>" for n in nombres)
        filas_f = "".join(
            f'<tr><td>{i + 1}. {e_(q)}</td>' + "".join(f"<td>{e_(e.respuestas[n][i])}</td>" for n in nombres) + "</tr>"
            for i, (q, _) in enumerate(PREGUNTAS))
        seccion_form = f"""
<h2>Formulario (10 preguntas de opción múltiple)</h2>
<div class="panel tabla"><table>
<thead><tr><th>Pregunta</th>{encabezado}</tr></thead>
<tbody>{filas_f}</tbody></table></div>"""

    entrevistas = [p for p in e.participantes if p.entrevista]
    seccion_evidencia = ""
    if entrevistas:
        seccion_evidencia = "<h2>Entrevistas grabadas</h2><ul>" + "".join(
            f"<li>{e_(p.nombre)}: <code>{e_(p.entrevista)}</code></li>" for p in entrevistas) + "</ul>"
    seccion_avisos = ""
    if e.avisos:
        seccion_avisos = ('<h2>Avisos de los datos</h2><ul class="avisos">'
                          + "".join(f"<li>{e_(a)}</li>" for a in e.avisos) + "</ul>")

    claro = "".join(f"--serie-{p.cuenta}:{COLOR_CLARO[i]};" for i, p in enumerate(e.participantes))
    oscuro = "".join(f"--serie-{p.cuenta}:{COLOR_OSCURO[i]};" for i, p in enumerate(e.participantes))
    clases = "".join(f".serie-{p.cuenta} {{ fill:var(--serie-{p.cuenta}); background:var(--serie-{p.cuenta}); }}"
                     for p in e.participantes)
    comando = ("validacion.py escenario" if e.modo == "escenario" else "validacion.py real participantes.json")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<style>
:root {{ color-scheme: light; --fondo:#fcfcfb; --tarjeta:#ffffff; --texto:#0b0b0b; --texto-2:#52514e; --tenue:#8a8984;
  --linea:#e6e5e1; --aviso-fondo:#fff4d6; --aviso-borde:#c98500; --nota-fondo:#e8f1fc; --nota-borde:#2a78d6; {claro} }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ color-scheme: dark; --fondo:#1a1a19; --tarjeta:#222221;
  --texto:#f0efec; --texto-2:#c3c2b7; --tenue:#8f8e86; --linea:#34332f; --aviso-fondo:#3a2f10; --aviso-borde:#eda100;
  --nota-fondo:#14263d; --nota-borde:#3987e5; {oscuro} }} }}
:root[data-theme="dark"] {{ color-scheme: dark; --fondo:#1a1a19; --tarjeta:#222221; --texto:#f0efec; --texto-2:#c3c2b7;
  --tenue:#8f8e86; --linea:#34332f; --aviso-fondo:#3a2f10; --aviso-borde:#eda100; --nota-fondo:#14263d; --nota-borde:#3987e5; {oscuro} }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--fondo); color:var(--texto); font:15px/1.5 -apple-system, "SF Pro Text", "Segoe UI", system-ui, sans-serif; }}
main {{ max-width:1040px; margin:0 auto; padding:24px 16px 48px; }}
h1 {{ font-size:1.6rem; margin:0 0 4px; }} h2 {{ font-size:1.15rem; margin:32px 0 8px; }}
p.sub {{ color:var(--texto-2); margin:0 0 16px; }}
.aviso {{ background:var(--aviso-fondo); border:1px solid var(--aviso-borde); border-radius:10px; padding:12px 14px; margin:0 0 20px; }}
.nota {{ background:var(--nota-fondo); border:1px solid var(--nota-borde); border-radius:10px; padding:12px 14px; margin:0 0 20px; }}
.tarjetas {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; }}
.tarjeta {{ background:var(--tarjeta); border:1px solid var(--linea); border-radius:12px; padding:12px 14px; }}
.tarjeta .t {{ color:var(--texto-2); font-size:.85rem; }} .tarjeta .v {{ font-size:1.6rem; font-weight:650; font-variant-numeric:tabular-nums; }}
.tarjeta .n {{ color:var(--tenue); font-size:.8rem; }}
.panel {{ background:var(--tarjeta); border:1px solid var(--linea); border-radius:12px; padding:14px; }}
.grafica {{ width:100%; height:auto; display:block; }}
.rejilla {{ stroke:var(--linea); stroke-width:1; }} .base {{ stroke:var(--tenue); stroke-width:1; }}
.hueco {{ fill:none; stroke:var(--tenue); stroke-width:1; stroke-dasharray:3 3; }}
.eje {{ fill:var(--texto-2); font-size:12px; }} .etiqueta {{ fill:var(--texto); font-size:13px; }}
.valor {{ fill:var(--texto); font-size:13px; font-variant-numeric:tabular-nums; }}
.marca {{ stroke:var(--tarjeta); stroke-width:2; outline:none; }} .marca:hover, .marca:focus {{ opacity:.82; }}
{clases}
.leyenda {{ display:flex; flex-wrap:wrap; gap:14px; margin:0 0 8px; color:var(--texto-2); font-size:.9rem; }}
.punto {{ display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:baseline; }}
.tabla {{ overflow-x:auto; }} table {{ border-collapse:collapse; width:100%; font-size:.88rem; }}
th, td {{ text-align:left; padding:7px 8px; border-bottom:1px solid var(--linea); vertical-align:top; }}
th {{ color:var(--texto-2); font-weight:600; }} td.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
pre {{ background:var(--tarjeta); border:1px solid var(--linea); border-radius:10px; padding:12px; overflow-x:auto; font-size:.75rem; }}
#tip {{ position:fixed; pointer-events:none; background:var(--texto); color:var(--fondo); padding:6px 9px; border-radius:6px;
  font-size:.82rem; opacity:0; transition:opacity .08s; max-width:280px; }}
footer {{ color:var(--tenue); font-size:.8rem; margin-top:32px; }}
</style>
</head>
<body>
<main>
{aviso}
<h1>Validación de producto · Nucleus</h1>
<p class="sub">{len(e.participantes)} participantes · {e_(m["periodo"]["desde"])} a {e_(m["periodo"]["hasta"])} ({m["periodo"]["dias"]} días)</p>

<section class="tarjetas" aria-label="Resumen">
{"".join(f'<div class="tarjeta"><div class="t">{e_(a)}</div><div class="v">{e_(v)}</div><div class="n">{e_(n)}</div></div>' for a, v, n in tarjetas)}
</section>

<h2>Hipótesis (umbrales definidos antes de medir)</h2>
<div class="panel tabla"><table>
<thead><tr><th></th><th>Hipótesis</th><th>Métrica</th><th>Umbral</th><th>Valor</th><th>Resultado</th></tr></thead>
<tbody>{filas_h}</tbody></table></div>

<h2 id="t-semanas">Sesiones hechas por semana</h2>
<div class="panel">
<div class="leyenda">{leyenda}</div>
{barras_agrupadas(m)}
</div>

<h2 id="t-adherencia">Adherencia (sesiones hechas / planeadas)</h2>
<div class="panel">{barras_horizontales(m, "adherencia_pct", "t-adherencia", "sin perfil")}</div>

<h2 id="t-reloj">Sesiones registradas con el Apple Watch</h2>
<div class="panel">{barras_horizontales(m, "sesiones_con_apple_watch_pct", "t-reloj", "sin Apple Watch")}</div>

<h2>Por participante (tabla de las gráficas)</h2>
<div class="panel tabla"><table>
<thead><tr><th>Participante</th><th>Nivel</th><th>Cuestionario</th><th>Equipo</th><th>Sesiones</th><th>Por semana</th>
<th>Completas</th><th>Terminadas antes</th><th>Abandonadas</th><th>Series</th><th>Con reloj</th><th>Sustituciones</th>
<th>Saltados</th><th>Series con molestia</th></tr></thead>
<tbody>{filas_p}</tbody></table></div>
<p class="sub">"Terminadas antes": la persona cerró la sesión con menos series de las planeadas (terminó antes o saltó ejercicios).
"Con reloj": sesiones en las que el Apple Watch grabó en Salud o mandó comandos; el Export no dice desde qué equipo llegó cada serie.</p>
{seccion_backend}
{seccion_form}
{seccion_evidencia}
{seccion_avisos}
<footer>{e_(e.aviso)} Generado con <code>{e_(comando)}</code>.</footer>
</main>
<div id="tip" role="tooltip"></div>
<script>
(function () {{
  var tip = document.getElementById("tip");
  function show(el, x, y) {{ tip.textContent = el.getAttribute("data-tip"); tip.style.left = (x + 12) + "px"; tip.style.top = (y + 12) + "px"; tip.style.opacity = 1; }}
  document.querySelectorAll("[data-tip]").forEach(function (el) {{
    el.addEventListener("mousemove", function (ev) {{ show(el, ev.clientX, ev.clientY); }});
    el.addEventListener("mouseleave", function () {{ tip.style.opacity = 0; }});
    el.addEventListener("focus", function () {{ var r = el.getBoundingClientRect(); show(el, r.left, r.top); }});
    el.addEventListener("blur", function () {{ tip.style.opacity = 0; }});
  }});
}})();
</script>
</body>
</html>
"""


def escribir_salidas(e: Entradas, carpeta_datos: Path, ruta_html: Path, sufijo: str) -> dict:
    m = calcular(e)
    carpeta_datos.mkdir(parents=True, exist_ok=True)
    with open(carpeta_datos / f"sesiones{sufijo}.csv", "w", newline="", encoding="utf-8") as archivo:
        w = csv.writer(archivo)
        w.writerow(["participante", "fecha", "inicio_local", "minutos", "series_plan", "series_hechas", "estado",
                    "con_apple_watch", "sustituciones", "saltados", "en_espera", "series_con_molestia", "origen"])
        for s in e.sesiones:
            w.writerow([s.participante, s.inicio.date().isoformat(), s.inicio.strftime("%H:%M"), numero(s.minutos),
                        numero(s.series_plan), s.series_hechas, s.estado, "sí" if s.con_reloj else "no",
                        s.sustituciones, s.saltados, s.en_espera, s.molestias,
                        e.modo])
    (carpeta_datos / f"metricas-uso{sufijo}.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ruta_html.write_text(reporte_html(m, e), encoding="utf-8")
    return m


# --------------------------------------------------------------------------------------
# Escenario: la simulación de uso con tres usuarios ficticios, en los formatos de los datos reales.
# --------------------------------------------------------------------------------------
SEMILLA = 20261130
MX = timezone(timedelta(hours=-6))  # Ciudad de México: sin horario de verano desde 2022.
INICIO = date(2026, 11, 9)  # lunes
DIAS = 21
AVISO = "Simulación de uso con tres usuarios ficticios (validacion.py, semilla 20261130)."
TIMEOUT_PROVEEDOR_MS = 15_000  # AI_PROVIDER_TIMEOUT_MS del backend
PEPPER_ESCENARIO = b"pepper-del-escenario-no-es-el-real"
RUTAS_AJENAS = ("/", "/wp-login.php", "/.env", "/.env.production", "/wp-admin/setup-config.php",
                "/.git/config", "/admin", "/robots.txt", "/favicon.ico", "/xmlrpc.php", "/config.json",
                "/phpmyadmin/", "/server-status", "/.aws/credentials", "/actuator/health", "/api/v1/users",
                "/cgi-bin/luci", "/wp-content/plugins/", "/vendor/phpunit/phpunit/src/Util/PHP/eval-stdin.php")
# Merges a main que Render despliega (render.yaml: autoDeployTrigger checksPass), hora local.
DESPLIEGUES = (datetime(2026, 11, 12, 18, 20, tzinfo=MX), datetime(2026, 11, 19, 17, 5, tzinfo=MX),
               datetime(2026, 11, 26, 20, 40, tzinfo=MX))
DORMIR_TRAS = timedelta(minutes=15)  # Render Free se duerme tras 15 min sin tráfico
PUERTO_RENDER = 10000


@dataclass(frozen=True)
class PerfilEscenario:
    clave: str
    nombre: str
    cuenta: str
    experiencia: str
    equipo: str
    dias: tuple[int, ...]  # 0 = lunes
    minutos: int
    series: int
    hora: float
    reloj: float  # probabilidad de usar el Apple Watch en una sesión (0 = sin reloj)
    adherencia: float
    salir_antes: float
    consiente_ia: bool
    dolor: float
    respuestas: tuple[str, ...]
    fecha_formulario: datetime


PERFILES = (
    PerfilEscenario(
        clave="alberto", nombre="Alberto Amador", cuenta="A", experiencia="intermediate",
        equipo="iPhone + Apple Watch", dias=(0, 1, 3, 4), minutos=60, series=18, hora=7.0,
        reloj=0.85, adherencia=0.92, salir_antes=0.10, consiente_ia=True, dolor=0.04,
        respuestas=("3–4 días", "Rutina de internet o redes", "En mi nivel", "Sí, a la primera",
                    "Siempre o casi siempre", "Que ajuste el peso de cada serie", "Mucho",
                    "Que la IA tarde o no responda", "$50–$99 MXN", "9–10"),
        fecha_formulario=datetime(2026, 11, 29, 21, 14, 3, tzinfo=MX),
    ),
    PerfilEscenario(
        clave="paloma", nombre="Paloma Villanueva", cuenta="B", experiencia="beginner",
        equipo="iPhone, sin reloj", dias=(0, 2, 4), minutos=45, series=12, hora=19.5,
        reloj=0.0, adherencia=0.90, salir_antes=0.12, consiente_ia=True, dolor=0.08,
        respuestas=("1–2 días", "Improvisaba", "En mi nivel", "Sí, pero me costó encontrar cómo",
                    "No tengo Apple Watch", "Que explique el porqué", "Algo",
                    "Encontrar opciones (terminar, saltar)", "$100–$199 MXN", "9–10"),
        fecha_formulario=datetime(2026, 11, 29, 22, 40, 51, tzinfo=MX),
    ),
    PerfilEscenario(
        clave="diego", nombre="Diego Chagoya", cuenta="C", experiencia="advanced",
        equipo="iPhone + Apple Watch", dias=(0, 1, 2, 3, 4), minutos=75, series=21, hora=6.0,
        reloj=0.95, adherencia=0.86, salir_antes=0.25, consiente_ia=False, dolor=0.05,
        respuestas=("5 o más", "App de registro (Hevy, Strong…)", "En mi nivel", "Sí, a la primera",
                    "Siempre o casi siempre", "Registrar desde el reloj", "Algo",
                    "Nada en particular", "$50–$99 MXN", "7–8"),
        fecha_formulario=datetime(2026, 11, 30, 7, 5, 26, tzinfo=MX),
    ),
)


def iso_swift(momento: datetime) -> str:
    """Como `JSONEncoder.dateEncodingStrategy = .iso8601`: UTC, sin fracciones."""
    return momento.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hora_local(dia: date, hora: float) -> datetime:
    minutos = int(round(hora * 60))
    return datetime(dia.year, dia.month, dia.day, minutos // 60, minutos % 60, tzinfo=MX)


def con_ms(rng: random.Random, momento: datetime) -> datetime:
    return momento + timedelta(milliseconds=rng.randint(0, 999))


def nuevo_id(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4)).upper()


def sesiones_del_escenario(rng: random.Random, p: PerfilEscenario) -> tuple[list[dict], dict[date, datetime]]:
    sesiones, inicios = [], {}
    for d in range(DIAS):
        dia = INICIO + timedelta(days=d)
        if d % 7 not in p.dias or rng.random() >= p.adherencia:
            continue
        inicio = hora_local(dia, p.hora) + timedelta(minutes=rng.randint(-25, 35))
        inicios[dia] = inicio
        ejercicios = [nuevo_id(rng) for _ in range(p.series // 3)]
        plan = [{"exerciseID": {"rawValue": ejercicios[i // 3]}, "prescription": {}} for i in range(p.series)]
        tirada = rng.random()
        if tirada < 0.03:
            ciclo, hechas = "abandoned", rng.randint(1, max(2, p.series // 5))
        elif tirada < 0.03 + p.salir_antes:
            ciclo, hechas = "completed", round(p.series * rng.uniform(0.55, 0.85))
        else:
            ciclo, hechas = "completed", p.series
        saltados = [ejercicios[-1]] if ciclo == "completed" and hechas == p.series and rng.random() < 0.10 else []
        if saltados:
            hechas -= 3
        en_espera = [ejercicios[0]] if rng.random() < 0.20 else []
        minutos = max(4, round(p.minutos * hechas / p.series * rng.uniform(0.92, 1.12)))
        molestia = rng.random() < p.dolor
        series = []
        for i in range(hechas):
            serie = {"id": {"rawValue": nuevo_id(rng)}, "exerciseID": plan[i]["exerciseID"],
                     "lifecycle": "completed", "performedAt": iso_swift(inicio + timedelta(minutes=minutos * i / hechas)),
                     "reps": 8, "unit": "kilograms", "weight": 40}
            if molestia and i == hechas // 2:
                serie["painFeedback"] = {"level": 1}
            series.append(serie)
        registro = {
            "id": {"rawValue": nuevo_id(rng)},
            "lifecycle": ciclo,
            "startedAt": iso_swift(inicio),
            "endedAt": iso_swift(inicio + timedelta(minutes=minutos)),
            "sets": series,
            "template": {"id": nuevo_id(rng), "plannedSets": plan, "title": "Sesión"},
        }
        if saltados or en_espera:
            registro["queue"] = {"deferred": [{"rawValue": x} for x in en_espera],
                                 "skipped": [{"rawValue": x} for x in saltados]}
        cambios = rng.choices((0, 1, 2), weights=(0.62, 0.30, 0.08))[0]
        if cambios:
            registro["substitutions"] = [
                {"original": {"rawValue": ejercicios[k]}, "replacement": {"rawValue": nuevo_id(rng)},
                 "reason": "occupied", "date": iso_swift(inicio)} for k in range(cambios)]
        if rng.random() < p.reloj:
            registro["healthRecording"] = {"state": "saved"}
        sesiones.append(registro)
    return sesiones, inicios


def peticiones_del_escenario(rng: random.Random, inicios: dict[str, dict[date, datetime]]) -> list[Peticion]:
    peticiones: list[Peticion] = []
    aperturas: dict[str, list[datetime]] = {}
    # Cada vez que se abre la app pide GET /health para despertar el servicio (contrato).
    for p in PERFILES:
        lista = []
        for d in range(DIAS):
            dia = INICIO + timedelta(days=d)
            if dia in inicios[p.clave]:
                lista.append(inicios[p.clave][dia] - timedelta(minutes=rng.randint(2, 9)))
                extra = rng.choices((0, 1, 2), weights=(0.45, 0.40, 0.15))[0]
            else:
                extra = rng.choices((0, 1, 2), weights=(0.50, 0.38, 0.12))[0]
            lista.extend(hora_local(dia, rng.uniform(8.0, 22.5)) for _ in range(extra))
        aperturas[p.clave] = sorted(lista)
        peticiones.extend(Peticion(con_ms(rng, a), "GET", "/health", 200, rng.randint(1, 6)) for a in lista)

    def apertura(clave: str, d: int, n: int = 0) -> datetime:
        dia = INICIO + timedelta(days=d)
        del_dia = [a for a in aperturas[clave] if a.date() == dia]
        if len(del_dia) > n:
            return del_dia[n]
        nueva = hora_local(dia, 20.0 + n)
        peticiones.append(Peticion(con_ms(rng, nueva), "GET", "/health", 200, rng.randint(1, 6)))
        return nueva

    def v1(cuenta: str | None, t: datetime, ruta: str, estado: int = 200, error: str | None = None) -> datetime:
        if error == "provider_timeout":
            duracion = TIMEOUT_PROVEEDOR_MS + rng.randint(3, 40)
        elif error:
            duracion = rng.randint(8, 30)
        elif ruta == "/v1/plan/propose":
            duracion = rng.randint(1800, 7200)
        elif ruta == "/v1/plan/explain":
            duracion = rng.randint(1200, 4200)
        else:
            duracion = rng.randint(20, 120)
        peticiones.append(Peticion(t, "POST", ruta, estado, duracion, cuenta, error))
        return t + timedelta(milliseconds=duracion + 120)

    # Sólo quien dio su consentimiento llama a /v1 (DI-3, DI-6). Diego no lo dio.
    for p in PERFILES:
        if p.consiente_ia:
            t = apertura(p.clave, 0) + timedelta(seconds=95)
            t = v1(p.cuenta, t, "/v1/session")
            t = v1(p.cuenta, t, "/v1/plan/propose")
            v1(p.cuenta, t, "/v1/plan/explain")
    # Alberto, semana 3, "Cambiar objetivo o fase": la IA se pasa del tiempo, la app sigue con
    # el motor local (ningún error bloquea el plan) y más tarde lo vuelve a pedir.
    t = v1("A", apertura("alberto", 15) + timedelta(seconds=40), "/v1/session/refresh")
    v1("A", t, "/v1/plan/propose", 504, "provider_timeout")
    t = v1("A", apertura("alberto", 15, 1) + timedelta(seconds=30), "/v1/session/refresh")
    t = v1("A", t, "/v1/plan/propose")
    v1("A", t, "/v1/plan/explain")
    # Paloma abre "Por qué tu plan es así"; la segunda vez el token venció: 401, renueva una
    # vez y reintenta una vez (contrato, tabla de errores).
    t = v1("B", apertura("paloma", 7) + timedelta(seconds=60), "/v1/session/refresh")
    v1("B", t, "/v1/plan/explain")
    # El token vencido no identifica a nadie: el 401 sale sin accountId.
    t = v1(None, apertura("paloma", 16) + timedelta(seconds=45), "/v1/plan/explain", 401, "unauthorized")
    t = v1("B", t, "/v1/session/refresh")
    v1("B", t, "/v1/plan/explain")
    # Un servicio público recibe escaneos todo el día: 404 sin cuenta.
    for d in range(DIAS):
        dia = INICIO + timedelta(days=d)
        for _ in range(rng.randint(3, 10)):
            metodo = rng.choices(("GET", "POST", "HEAD"), weights=(0.8, 0.12, 0.08))[0]
            peticiones.append(Peticion(con_ms(rng, hora_local(dia, rng.uniform(0, 23.9))), metodo,
                                       rng.choice(RUTAS_AJENAS), 404, rng.randint(1, 3), codigo_error="not_found"))
    # Alguien prueba llaves contra /v1/session: 10 fallos por minuto desde la misma IP y luego 429
    # (contrato, POST /v1/session). Ninguno abre sesión, así que no hay accountId.
    t = datetime(2026, 11, 18, 3, 12, 7, tzinfo=MX)
    for intento in range(13):
        estado, codigo = (401, "unauthorized") if intento < 10 else (429, "rate_limited")
        peticiones.append(Peticion(con_ms(rng, t), "POST", "/v1/session", estado, rng.randint(2, 9), codigo_error=codigo))
        t += timedelta(seconds=rng.uniform(1.5, 4.0))
    # Un cuerpo de más de 32 KB se corta antes de leerlo: 413.
    peticiones.append(Peticion(con_ms(rng, datetime(2026, 11, 22, 14, 41, 30, tzinfo=MX)), "POST", "/v1/plan/propose",
                               413, 3, codigo_error="payload_too_large"))
    return peticiones


def id_de_cuenta(cuenta: str) -> str:
    """Como el backend: HMAC-SHA256(pepper, "dev:<id de llave>") en hex, con un pepper propio del escenario."""
    id_llave = hashlib.sha256(f"llave-escenario-{cuenta}".encode()).hexdigest()[:12]
    return hmac.new(PEPPER_ESCENARIO, f"dev:{id_llave}".encode(), hashlib.sha256).hexdigest()


def fin_de(x: Peticion) -> datetime:
    return x.momento.astimezone(timezone.utc) + timedelta(milliseconds=x.duracion_ms)


def ciclo_de_vida(rng: random.Random, peticiones: list[Peticion],
                  despliegues: tuple[datetime, ...]) -> list[tuple[datetime, dict]]:
    """Arranques y cierres del proceso en Render Free (src/server.ts).

    Se duerme 15 min después de la última petición (SIGTERM → "cerrando") y la siguiente lo
    despierta ("API escuchando" antes de atenderla). Un despliegue cierra la versión vieja y
    arranca la nueva. El health check de Render no cuenta: va en debug y no lo despierta.
    """
    escuchando = {"port": PUERTO_RENDER, "nodeEnv": "production", "msg": "API escuchando"}
    cerrando = {"signal": "SIGTERM", "msg": "cerrando"}
    marcas = sorted([(x.momento.astimezone(timezone.utc), fin_de(x), False) for x in peticiones]
                    + [(d.astimezone(timezone.utc), d.astimezone(timezone.utc), True) for d in despliegues],
                    key=lambda m: m[0])
    eventos: list[tuple[datetime, dict]] = []
    despierto_hasta: datetime | None = None
    for inicio, termina, es_despliegue in marcas:
        if despierto_hasta is not None and inicio - despierto_hasta > DORMIR_TRAS + timedelta(seconds=10):
            eventos.append((despierto_hasta + DORMIR_TRAS + timedelta(milliseconds=rng.randint(200, 4000)), cerrando))
            despierto_hasta = None
        if despierto_hasta is None:
            eventos.append((inicio - timedelta(milliseconds=rng.randint(300, 1500)), escuchando))
        elif es_despliegue:
            eventos.append((inicio, cerrando))
            eventos.append((inicio + timedelta(milliseconds=rng.randint(1500, 3500)), escuchando))
        despierto_hasta = max(despierto_hasta or termina, termina)
    if despierto_hasta is not None:
        eventos.append((despierto_hasta + DORMIR_TRAS + timedelta(milliseconds=rng.randint(200, 4000)), cerrando))
    return eventos


def lineas_pino(rng: random.Random, peticiones: list[Peticion],
                despliegues: tuple[datetime, ...] = ()) -> list[str]:
    """Como `src/http/logger.ts` y `src/server.ts`. La línea de una petición se escribe al
    terminar: su `time` es inicio + duración."""
    eventos: list[tuple[datetime, dict]] = []
    for x in peticiones:
        entrada: dict[str, object] = {"requestId": str(uuid.UUID(int=rng.getrandbits(128), version=4))}
        if x.cuenta is not None:
            entrada["accountId"] = id_de_cuenta(x.cuenta)
        entrada.update({"method": x.metodo, "path": x.ruta, "status": x.estado, "durationMs": x.duracion_ms})
        if x.codigo_error is not None:
            entrada["errorCode"] = x.codigo_error
        entrada["msg"] = "petición"
        eventos.append((fin_de(x), entrada))
    eventos += ciclo_de_vida(rng, peticiones, despliegues)

    lineas = []
    for momento, campos in sorted(eventos, key=lambda ev: ev[0]):
        estado = campos.get("status", 200)
        linea = {
            "level": 50 if estado >= 500 else 40 if estado >= 400 else 30,
            "time": momento.strftime("%Y-%m-%dT%H:%M:%S.") + f"{momento.microsecond // 1000:03d}Z",
            "pid": 7,
            "hostname": "srv-nucleus-api",
            **campos,
        }
        lineas.append(json.dumps(linea, ensure_ascii=False, separators=(",", ":")))
    return lineas


@dataclass(frozen=True)
class Escenario:
    exports: dict[str, dict]  # ruta relativa → Export
    formulario: list[list[str]]  # encabezado y filas
    logs: list[str]
    config: dict


@dataclass(frozen=True)
class Huellas:
    sesiones: frozenset[str]
    cuentas: frozenset[str]
    formulario: frozenset[str]


def construir_escenario() -> Escenario:
    """Todo el escenario en memoria, siempre igual (semilla fija)."""
    rng = random.Random(SEMILLA)
    inicios: dict[str, dict[date, datetime]] = {}
    exports, participantes = {}, []
    for p in PERFILES:
        sesiones, inicios[p.clave] = sesiones_del_escenario(rng, p)
        ruta = f"exports/{p.clave}.json"
        exports[ruta] = {
            "schemaVersion": 1,
            "exportedAt": iso_swift(datetime(2026, 11, 29, 21, 0, tzinfo=MX)),
            "blocks": [], "exercises": [], "gyms": [], "restrictions": [], "sessions": sesiones,
            "profile": {"experience": p.experiencia, "trainingDaysPerWeek": len(p.dias),
                        "usualSessionMinutes": p.minutos},
        }
        participantes.append({"nombre": p.nombre, "export": ruta, "equipo": p.equipo})
    formulario = [["Marca temporal", "Nombre", *[q for q, _ in PREGUNTAS]]]
    formulario += [[p.fecha_formulario.strftime("%d/%m/%Y %H:%M:%S"), p.nombre, *p.respuestas] for p in PERFILES]
    logs = lineas_pino(rng, peticiones_del_escenario(rng, inicios), DESPLIEGUES)
    config = {
        "tipo": "escenario",
        "aviso": AVISO,
        "periodo": {"desde": INICIO.isoformat(), "hasta": (INICIO + timedelta(days=DIAS - 1)).isoformat()},
        "utc_offset": "-06:00",
        "formulario": "respuestas-formulario.csv",
        "columna_participante": "Nombre",
        "logs": "render-logs.ndjson",
        "participantes": participantes,
    }
    return Escenario(exports=exports, formulario=formulario, logs=logs, config=config)


@functools.lru_cache(maxsize=1)
def huellas_del_escenario() -> Huellas:
    """Lo que delata un archivo del escenario sin etiquetarlo: sus IDs, cuentas y marcas."""
    escenario = construir_escenario()
    return Huellas(
        sesiones=frozenset(id_de(s.get("id")) for e in escenario.exports.values() for s in e["sessions"]),
        cuentas=frozenset(id_de_cuenta(p.cuenta) for p in PERFILES),
        formulario=frozenset(fila[0] for fila in escenario.formulario[1:]),
    )


def generar_escenario(carpeta: Path = AQUI) -> dict:
    escenario = construir_escenario()
    datos = carpeta / "datos"
    (datos / "exports").mkdir(parents=True, exist_ok=True)
    for ruta, export in escenario.exports.items():
        (datos / ruta).write_text(json.dumps(export, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
    with open(datos / "respuestas-formulario.csv", "w", newline="", encoding="utf-8") as archivo:
        csv.writer(archivo).writerows(escenario.formulario)
    (datos / "render-logs.ndjson").write_text("\n".join(escenario.logs) + "\n", encoding="utf-8")
    ruta_config = datos / "participantes.json"
    ruta_config.write_text(json.dumps(escenario.config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entradas = cargar_entradas(ruta_config, permitir_escenario=True)
    return escribir_salidas(entradas, datos, carpeta / "reporte-validacion.html", "")


# --------------------------------------------------------------------------------------
# Plantilla y línea de comandos
# --------------------------------------------------------------------------------------
PLANTILLA = {
    "periodo": {"desde": "AAAA-MM-DD", "hasta": "AAAA-MM-DD"},
    "utc_offset": "-06:00",
    "formulario": "formulario.csv",
    "columna_participante": "Nombre",
    "logs": "render.log",
    "participantes": [
        {"nombre": "Nombre Apellido 1", "export": "exports/participante-1.json", "equipo": "iPhone + Apple Watch",
         "entrevista": "entrevistas/participante-1.mp4"},
        {"nombre": "Nombre Apellido 2", "export": "exports/participante-2.json", "equipo": "iPhone, sin reloj",
         "entrevista": "entrevistas/participante-2.mp4"},
        {"nombre": "Nombre Apellido 3", "export": "exports/participante-3.json", "equipo": "iPhone + Apple Watch",
         "entrevista": "entrevistas/participante-3.mp4"},
    ],
}


def crear_plantilla(carpeta: Path) -> Path:
    ruta = carpeta / "participantes.json"
    if ruta.exists():
        raise ErrorDeDatos(f"{ruta} ya existe; no se sobrescribe.")
    for sub in ("exports", "entrevistas"):
        (carpeta / sub).mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(PLANTILLA, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reporte de validación de Nucleus.")
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("escenario", help="Genera la simulación de uso y su reporte.")
    real = sub.add_parser("real", help="Genera el reporte con los datos reales.")
    real.add_argument("config", type=Path, help="participantes.json")
    real.add_argument("--salida", type=Path, help="Carpeta del reporte (por omisión, <carpeta del config>/reporte).")
    plantilla = sub.add_parser("plantilla", help="Crea participantes.json para empezar.")
    plantilla.add_argument("carpeta", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.comando == "escenario":
            m = generar_escenario()
            t = m["totales"]
            print(f"{AVISO}\nSesiones {t['sesiones_hechas']}/{t['sesiones_planeadas']} · adherencia "
                  f"{t['adherencia_pct']} % · reporte en {AQUI / 'reporte-validacion.html'}")
        elif args.comando == "real":
            entradas = cargar_entradas(args.config.resolve())
            salida = (args.salida or args.config.resolve().parent / "reporte").resolve()
            m = escribir_salidas(entradas, salida, salida / "reporte-validacion.html", "")
            t = m["totales"]
            print(f"Sesiones {t['sesiones_hechas']}/{t['sesiones_planeadas']} · adherencia {t['adherencia_pct']} % · "
                  f"{t['respuestas_del_formulario']} respuestas · reporte en {salida / 'reporte-validacion.html'}")
            for aviso in entradas.avisos:
                print(f"Aviso: {aviso}")
        else:
            print(f"Plantilla en {crear_plantilla(args.carpeta.resolve())}. Llénala y corre el comando real.")
    except ErrorDeDatos as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
