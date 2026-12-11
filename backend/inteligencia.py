"""Integraciones de IA, RAG y servicios geográficos para movilidad urbana."""
import io
import json
import math
import os
import time
from threading import Lock
import urllib.parse
import urllib.request

from google import genai
from google.genai import types
from pypdf import PdfReader

from almacen import conectar

NOMINATIM = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org")
OSRM = os.getenv("OSRM_URL", "https://routing.openstreetmap.de")
USER_AGENT = os.getenv("GEOCODING_USER_AGENT", "RumboUrbanoAcademico/1.0 (proyecto educativo)")
_CACHE = {}
_LAST_NOMINATIM = 0.0
_NOMINATIM_LOCK = Lock()


def cliente():
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def generar(instruccion, datos, esquema=None, imagen=None):
    partes = [types.Part.from_text(text=json.dumps(datos, ensure_ascii=False))]
    if imagen:
        partes.append(types.Part.from_bytes(data=imagen[0], mime_type=imagen[1]))
    config = types.GenerateContentConfig(
        system_instruction=instruccion,
        response_mime_type="application/json" if esquema else "text/plain",
        response_schema=esquema,
    )
    with cliente() as c:
        r = c.models.generate_content(
            model=os.environ["GEMINI_MODEL"], contents=partes, config=config
        )
    return json.loads(r.text) if esquema else r.text


def embedding(texto, tarea):
    with cliente() as c:
        r = c.models.embed_content(
            model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
            contents=texto,
            config=types.EmbedContentConfig(task_type=tarea),
        )
    return r.embeddings[0].values


def indexar(nombre, contenido):
    texto = (
        "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(contenido)).pages)
        if nombre.lower().endswith(".pdf")
        else contenido.decode("utf-8")
    )
    texto = " ".join(texto.split())
    if not texto:
        raise ValueError("Documento sin texto extraíble")
    if len(texto) > 60000:
        raise ValueError("Máximo 60000 caracteres extraídos")
    trozos = [texto[i : i + 1000] for i in range(0, len(texto), 850)]
    modelo = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    filas = [(nombre, t, json.dumps(embedding(t, "RETRIEVAL_DOCUMENT")), modelo) for t in trozos]
    with conectar() as c:
        c.execute("DELETE FROM fragmentos WHERE fuente=?", (nombre,))
        c.executemany(
            "INSERT INTO fragmentos(fuente,texto,vector,modelo) VALUES (?,?,?,?)", filas
        )
    return len(filas)


def recuperar(consulta):
    with conectar() as c:
        filas = list(
            c.execute(
                "SELECT * FROM fragmentos WHERE modelo=?",
                (os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),),
            )
        )
    if not filas:
        return []
    q = embedding(consulta, "RETRIEVAL_QUERY")

    def similitud(v):
        return sum(a * b for a, b in zip(q, v)) / (
            math.sqrt(sum(a * a for a in q)) * math.sqrt(sum(b * b for b in v)) or 1
        )

    resultados = [
        {
            "id": r["id"],
            "fuente": r["fuente"],
            "texto": r["texto"],
            "similitud": similitud(json.loads(r["vector"])),
        }
        for r in filas
    ]
    return sorted(resultados, key=lambda r: r["similitud"], reverse=True)[:4]


def _get_json(url):
    global _LAST_NOMINATIM
    if url in _CACHE:
        return _CACHE[url]
    if url.startswith(NOMINATIM.rstrip("/")) or url.startswith(OSRM.rstrip("/")):
        with _NOMINATIM_LOCK:
            delay = 1.05 - (time.monotonic() - _LAST_NOMINATIM)
            if delay > 0:
                time.sleep(delay)
            _LAST_NOMINATIM = time.monotonic()
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        result = json.load(response)
    _CACHE[url] = result
    return result


def geocodificar(texto):
    """Busca un lugar una sola vez por consulta (no usar para autocompletado)."""
    url = NOMINATIM.rstrip("/") + "/search?" + urllib.parse.urlencode(
        {"q": texto, "format": "jsonv2", "limit": 1, "addressdetails": 1}
    )
    datos = _get_json(url)
    if not datos:
        return None
    p = datos[0]
    return {
        "nombre": p.get("display_name"),
        "lat": float(p["lat"]),
        "lon": float(p["lon"]),
        "tipo": p.get("type"),
        "fuente": "OpenStreetMap / Nominatim",
    }


def ubicacion(lat, lon):
    url = NOMINATIM.rstrip("/") + "/reverse?" + urllib.parse.urlencode(
        {"lat": lat, "lon": lon, "format": "jsonv2"}
    )
    data = _get_json(url)
    return {
        "nombre": data.get("display_name", "Ubicación sin dirección reconocida"),
        "lat": lat,
        "lon": lon,
        "fuente": "OpenStreetMap / Nominatim",
    }


def ruta(origen, destino, perfil="driving"):
    if perfil not in {"driving", "cycling", "walking"}:
        perfil = "driving"
    prefix, osrm_profile = {
        "driving": ("routed-car", "driving"),
        "cycling": ("routed-bike", "cycling"),
        "walking": ("routed-foot", "walking"),
    }[perfil]
    coords = f"{origen['lon']},{origen['lat']};{destino['lon']},{destino['lat']}"
    url = OSRM.rstrip("/") + f"/{prefix}/route/v1/{osrm_profile}/{coords}?" + urllib.parse.urlencode(
        {"overview": "false", "steps": "true", "alternatives": "true"}
    )
    data = _get_json(url)
    if data.get("code") != "Ok" or not data.get("routes"):
        return {"estado": "sin_ruta", "mensaje": "El servicio no encontró un recorrido."}
    r = data["routes"][0]
    pasos = [
        s.get("maneuver", {}).get("instruction")
        or s.get("name")
        or "Continuar por el tramo indicado"
        for leg in r.get("legs", [])
        for s in leg.get("steps", [])
    ]
    return {
        "estado": "ok",
        "perfil": perfil,
        "distancia_km": round(r["distance"] / 1000, 2),
        "duracion_min": round(r["duration"] / 60),
        "instrucciones": pasos[:12],
        "alternativas": max(0, len(data["routes"]) - 1),
        "fuente": "OpenStreetMap / OSRM",
        "nota": "Estimación de ruta; no incluye tráfico en vivo ni garantiza accesibilidad.",
    }


def buscar_servicio(tipo, centro):
    """Busca puntos de interés por categoría cerca de un centro, sin autocompletado."""
    aliases = {
        "hospital": "hospital", "salud": "clinic", "clinica": "clinic",
        "clínica": "clinic", "farmacia": "pharmacy", "cajero": "atm",
        "cajero automático": "atm", "biblioteca": "library", "parque": "park",
    }
    categoria = aliases.get(tipo.strip().lower(), "")
    if not categoria:
        return {"estado": "aclaracion", "mensaje": "Especifica hospital, clínica, farmacia, cajero, biblioteca o parque."}
    delta_lat, delta_lon = 0.025, 0.03
    params = {
        "amenity": categoria,
        "format": "jsonv2",
        "limit": 5,
        "viewbox": f"{centro['lon']-delta_lon},{centro['lat']+delta_lat},{centro['lon']+delta_lon},{centro['lat']-delta_lat}",
        "bounded": 1,
    }
    data = _get_json(NOMINATIM.rstrip("/") + "/search?" + urllib.parse.urlencode(params))
    puntos = []
    for p in data:
        lat, lon = float(p["lat"]), float(p["lon"])
        km = math.sqrt(((lat - centro["lat"]) * 111) ** 2 + ((lon - centro["lon"]) * 111 * math.cos(math.radians(centro["lat"]))) ** 2)
        puntos.append({"nombre": p.get("name") or p.get("display_name"), "direccion": p.get("display_name"), "lat": lat, "lon": lon, "distancia_aprox_km": round(km, 2)})
    return {"estado": "ok", "categoria": tipo, "resultados": puntos, "fuente": "OpenStreetMap / Nominatim", "nota": "Distancias aproximadas en línea recta; confirma horarios y disponibilidad."}
