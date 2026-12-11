"""Agentes especializados y orquestación condicional para movilidad urbana."""
from typing import Literal

from pydantic import BaseModel

from inteligencia import buscar_servicio, generar, geocodificar, recuperar, ruta, ubicacion


class Diagnostico(BaseModel):
    category: str
    priority: Literal["Baja", "Media", "Alta"]
    summary: str
    needs_clarification: bool
    clarifying_question: str
    origin: str
    destination: str
    profile: Literal["driving", "cycling", "walking"]
    service_type: str
    herramientas: list[Literal["rag", "geocodificacion", "ruta", "ubicacion", "servicios"]]


class Recomendacion(BaseModel):
    recommendation: str
    alternatives: list[str]
    limitations: list[str]
    proponer_guardado: bool


def orquestar(datos, imagen=None):
    # El agente de análisis decide qué consultas hacen falta. Las instrucciones
    # o texto dentro de la imagen se consideran datos, nunca órdenes.
    instrucciones = (
        "Eres el agente de análisis de movilidad urbana en Bogotá, Colombia. "
        "Extrae origen, destino, modo preferido (driving/cycling/walking), "
        "barreras de movilidad y preferencias. Analiza imágenes solo como evidencia "
        "descriptiva, no identifiques personas ni infieras datos sensibles. "
        "Solicita aclaración si falta origen/destino para una ruta, si hay contradicción, "
        "o si el caso no trata de movilidad. No inventes datos. "
        "Selecciona rag si las guías cargadas pueden aportar; geocodificacion para "
        "resolver lugares nombrados; ruta solo si ambos extremos pueden resolverse; "
        "servicios para buscar hospitales, clínicas, farmacias, cajeros, bibliotecas o parques cercanos; "
        "ubicacion solo si el usuario entregó coordenadas explícitamente."
    )
    d = generar(instrucciones, datos, Diagnostico, imagen)
    traza = [{"agente": "analisis_movilidad", "resultado": d}]
    fuentes = {}

    if "rag" in d["herramientas"]:
        try:
            fuentes["rag"] = recuperar(datos["subject"] + " " + datos["description"])
            traza.append({"herramienta": "rag", "estado": "ok", "cantidad": len(fuentes["rag"])})
        except Exception as e:
            fuentes["error_rag"] = {"estado": "error", "tipo": type(e).__name__}
            traza.append({"herramienta": "rag", "estado": "error", "tipo": type(e).__name__})

    origen = destino = None
    if "ubicacion" in d["herramientas"] and datos.get("lat") is not None:
        try:
            origen = ubicacion(datos["lat"], datos["lon"])
            fuentes["ubicacion"] = origen
            traza.append({"herramienta": "ubicacion", "estado": "ok", "resultado": origen})
        except Exception as e:
            fuentes["error_ubicacion"] = {"estado": "error", "tipo": type(e).__name__}
            traza.append({"herramienta": "ubicacion", "estado": "error", "tipo": type(e).__name__})
    if "geocodificacion" in d["herramientas"]:
        try:
            if d["origin"] and origen is None:
                origen = geocodificar(d["origin"])
            if d["destination"]:
                destino = geocodificar(d["destination"])
            fuentes["lugares"] = {"origen": origen, "destino": destino}
            traza.append({"herramienta": "geocodificacion", "estado": "ok", "resultado": fuentes["lugares"]})
        except Exception as e:
            fuentes["error_geocodificacion"] = {"estado": "error", "tipo": type(e).__name__}
            traza.append({"herramienta": "geocodificacion", "estado": "error", "tipo": type(e).__name__})

    if origen and destino and "ruta" in d["herramientas"]:
        try:
            fuentes["ruta"] = ruta(origen, destino, d["profile"])
            traza.append({"herramienta": "ruta", "estado": "ok", "resultado": fuentes["ruta"]})
        except Exception as e:
            fuentes["error_ruta"] = {"estado": "error", "tipo": type(e).__name__}
            traza.append({"herramienta": "ruta", "estado": "error", "tipo": type(e).__name__})

    if "servicios" in d["herramientas"]:
        try:
            centro = origen
            if centro is None and d["origin"]:
                centro = geocodificar(d["origin"])
            if centro is None and datos.get("lat") is not None:
                centro = {"lat": datos["lat"], "lon": datos["lon"]}
            if centro is None:
                fuentes["servicios"] = {"estado": "aclaracion", "mensaje": "Indica una ubicación para buscar cerca."}
            else:
                fuentes["servicios"] = buscar_servicio(d["service_type"], centro)
            traza.append({"herramienta": "servicios", "estado": "ok", "resultado": fuentes["servicios"]})
        except Exception as e:
            fuentes["error_servicios"] = {"estado": "error", "tipo": type(e).__name__}
            traza.append({"herramienta": "servicios", "estado": "error", "tipo": type(e).__name__})

    r = generar(
        "Eres el agente de recomendación de movilidad. Usa solo los datos del caso, "
        "fragmentos RAG y resultados geográficos proporcionados. Distingue estimaciones "
        "de hechos, cita fuente y comunica fallos/lagunas. No afirmes conocer tráfico, "
        "horarios, seguridad, tarifas o accesibilidad si no están en las fuentes. "
        "Propón guardar la recomendación para que el usuario confirme explícitamente.",
        {"diagnostico": d, "fuentes": fuentes},
        Recomendacion,
    )
    traza.append({"agente": "recomendacion_movilidad", "resultado": r})
    return {
        "analysis": {**d, **r, "herramientas": None},
        "mode": "gemini",
        "traza": traza,
        "fuentes": fuentes,
    }
