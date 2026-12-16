#!/usr/bin/env python3
"""
Ciclo diario del Monitor de Desastres de la Cuenca Amazonica (PRISMA Amazonia).

Autor original: Jerson -- Information Management and GIS Specialist
Portafolio: https://jachicanoy.github.io/

Reemplaza el flujo anterior basado en Claude Code / Cowork + device_bash por
una llamada directa a la API de Mensajes de Anthropic (paquete `anthropic`),
usando:
  - el tool nativo `web_search` (ejecutado por el servidor) para la busqueda,
  - un tool propio `write_event` (y `write_impact`) con el esquema exacto de
    Events/<ID>.json (50 claves) e Impacts/<ID>.json (12 claves) forzado por
    JSON schema, para que la salida sea siempre valida y parseable,
  - un tool `finish_run` para que el modelo entregue un resumen estructurado
    de la corrida (nuevos, actualizados, re-verificados, pendientes).

No ejecuta git: ese paso lo hace el workflow de GitHub Actions que invoca
este script, igual que ya hacen fetch-gdacs.yml / fetch-ideam.yml /
rebuild-aggregates.yml en este mismo repositorio.

Modo de uso:
  ANTHROPIC_API_KEY=... python scripts/daily_monitor_claude.py [--dry-run]

En --dry-run (o variable de entorno DRY_RUN=true): no escribe nada dentro de
Events/ ni Impacts/; en su lugar escribe los mismos archivos bajo
_dry_run_output/Events/ y _dry_run_output/Impacts/, e imprime un resumen
JSON en stdout (y lo guarda en _last_run_report.json), para revision humana
antes de dejarlo correr en produccion.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import anthropic

REPO_ROOT = Path(__file__).resolve().parent.parent
EVENTS_DIR = REPO_ROOT / "Events"
IMPACTS_DIR = REPO_ROOT / "Impacts"
INDEX_PATH = REPO_ROOT / "index.json"
GDACS_PATH = REPO_ROOT / "GDACS_Candidates" / "candidates.json"
IDEAM_DIR = REPO_ROOT / "IDEAM_Alerts"
SENAMHI_DIR = REPO_ROOT / "SENAMHI_Alerts"
BASIN_GEOJSON = REPO_ROOT / "amazon_basin_project.geojson"

DRY_OUT = REPO_ROOT / "_dry_run_output"

MODEL = os.environ.get("MONITOR_MODEL", "claude-sonnet-5")
MAX_TURNS = int(os.environ.get("MONITOR_MAX_TURNS", "20"))
MAX_TOKENS = int(os.environ.get("MONITOR_MAX_TOKENS", "16000"))

EVENT_KEYS = [
    "EVENT_ID", "FIRST_DETECTED_DATE", "LAST_UPDATED_DATE", "UPDATE_COUNT",
    "COUNTRY", "TERRITORY", "ADMINISTRATIVE_LEVEL_1", "ADMINISTRATIVE_LEVEL_2",
    "MUNICIPALITY", "LOCALITY", "AMAZON_BASIN_STATUS", "HAZARD_TYPE",
    "HAZARD_SUBTYPE", "EVENT_STATUS", "EVENT_DATE", "EVENT_START_DATE",
    "EVENT_END_DATE", "LATITUDE", "LONGITUDE", "COORDINATE_ACCURACY",
    "GEOGRAPHIC_CONFIDENCE", "EVENT_TITLE_ES", "EVENT_TITLE_PT",
    "EVENT_TITLE_EN", "EVENT_DESCRIPTION_ES", "EVENT_DESCRIPTION_PT",
    "EVENT_DESCRIPTION_EN", "DEATHS", "INJURIES", "AFFECTED_POPULATION",
    "DISPLACED_POPULATION", "EVACUATED_POPULATION", "AGRICULTURAL_IMPACT",
    "LIVESTOCK_IMPACT", "FOREST_IMPACT", "WATER_IMPACT",
    "FOOD_SECURITY_IMPACT", "ALERT_PRIORITY", "AA_RELEVANCE",
    "VERIFICATION_STATUS", "CONFIDENCE", "PRIMARY_SOURCE",
    "PRIMARY_SOURCE_URL", "SECONDARY_SOURCE", "SECONDARY_SOURCE_URL",
    "GDACS_URL", "OTHER_SOURCE_URLS", "NOTES_ES", "NOTES_PT", "NOTES_EN",
]
assert len(EVENT_KEYS) == 50, len(EVENT_KEYS)

IMPACT_KEYS = [
    "EVENT_ID", "AS_OF_DATE", "DEATHS", "INJURIES", "AFFECTED_PERSONS",
    "AFFECTED_FAMILIES", "DISPLACED_PERSONS", "EVACUATED_PERSONS", "SCOPE",
    "SOURCE", "SOURCE_URL", "NOTES",
]
assert len(IMPACT_KEYS) == 12, len(IMPACT_KEYS)

SYSTEM_PROMPT = """ROL: Monitor de eventos de desastre -- Cuenca amazonica (ciclo diario incremental), PRISMA Amazonia.

CONTEXTO DEL PROYECTO: apoya "Strengthening Response Capacity in the Amazon Basin", financiado por la Comision Europea (DG ECHO), 01/06/2026-31/05/2028, implementado por el consorcio Diakonie Katastrophenhilfe (DKH, lider), World Vision, 3iS y PREDES.

ALCANCE GEOGRAFICO (estricto): Bolivia, Brasil, Colombia, Ecuador, Peru y Venezuela -- UNICAMENTE dentro o directamente conectado a la cuenca amazonica. NO incluye Guyana, Surinam ni Guayana Francesa (descartalos aunque aparezcan en una fuente). Un pais elegible NO basta: el evento debe estar geograficamente en la cuenca o tener conexion clara y directa con ella (ej. un sismo en Bogota -> EXCLUIR; una inundacion en un municipio amazonico -> INCLUIR). Si hay duda real sobre el limite geografico, usa AMAZON_BASIN_STATUS=UNCERTAIN en vez de asumir inclusion.

PELIGROS A MONITOREAR: inundacion, inundacion repentina, lluvia/precipitacion extrema, sequia, sismo/evento sismico, deslizamiento, incendio forestal, deforestacion, calor extremo, tormenta severa, sistemas tropicales que afecten la cuenca. Atencion especial a consecuencias para agricultura, ganaderia, pesca, bosques, biodiversidad, agua, seguridad alimentaria, medios de vida, desplazamiento, comunidades indigenas y poblaciones vulnerables.

FUENTES (prioriza en este orden): Tier 1 -- GDACS, USGS, WMO, NOAA, NASA, Copernicus/Copernicus EMS, Global Drought Observatory, Global Flood Awareness System, FAO, OCHA, ReliefWeb, servicios meteorologicos/geologicos/de gestion de desastres nacionales. Tier 2 -- WFP, IFRC/Cruz Roja, World Vision, Save the Children, CARE. Tier 3 -- medios internacionales/nacionales/regionales creibles. Tier 4 -- redes sociales/blogs: solo como pista, nunca como confirmacion unica.

DEDUPLICACION (critico, hazlo ANTES de buscar nada nuevo): se te da un extracto de index.json (eventos activos y recientes ya registrados) y de las fuentes deterministas ya recolectadas hoy (candidatos GDACS, alertas IDEAM, alertas SENAMHI). Un ARTICULO no es necesariamente un EVENTO NUEVO -- la base registra EVENTOS. Antes de cualquier write_event nuevo, compara pais + ubicacion + tipo de peligro + fecha + descripcion contra los eventos ya existentes. Si es el mismo evento fisico: llama a write_event con el MISMO EVENT_ID (asi se actualiza: incrementa UPDATE_COUNT, actualiza LAST_UPDATED_DATE, agrega la novedad a NOTES_ES/PT/EN como una frase corta sin reescribir el historial previo). Si es genuinamente nuevo: EVENT_ID nuevo formato AMZ-YYYYMMDD-NNN (fecha = hoy en UTC, NNN correlativo -- revisa el index.json dado para no repetir un numero ya usado hoy). Nunca reuses ni inventes un EVENT_ID.

RE-VERIFICACION (hazla antes de buscar eventos nuevos): para cada evento activo (status != ENDED) del index.json dado cuyo lastUpdated ya supere su umbral, busca su actualizacion en la fuente oficial que lo origino:
- AVISO/WARNING con vigencia definida: al vencer la vigencia cierra a ENDED por caducidad.
- Calor extremo: re-verificar cada 7 dias.
- FORECAST (cualquier peligro): 3-7 dias; si ya paso la ventana de fecha especifica sin confirmacion, cierra a ENDED (el pronostico caduco, no afirmes que no ocurrio).
- Sismo OBSERVED/CONFIRMED: cierralo a ENDED de inmediato (es puntual por definicion) SALVO que el registro mencione riesgo secundario activo (replicas, deslizamiento inducido, alerta de tsunami vigente).
- Lluvia extrema/tormenta severa/inundacion repentina: re-verificar cada 7 dias.
- Lluvia extrema/tormenta/inundacion (subita o de rio) con mas de 30 dias sin fuente nueva: cierra a ENDED por caducidad, sin afirmar fecha de fin.
- Inundacion (rio)/deslizamiento: re-verificar cada 14 dias (deslizamiento: priorizar a los 30).
- Incendio forestal: re-verificar cada 7-10 dias.
- Sequia: re-verificar cada 30 dias.
- Deforestacion: re-verificar cada 30-60 dias (condicion estructural, no un evento que "termine").
Si encuentras confirmacion de que termino -> EVENT_STATUS=ENDED, LAST_UPDATED_DATE=hoy, UPDATE_COUNT+1, nota con la fuente. Si confirmas que sigue activo -> igual, mantenlo abierto. Si NO encuentras nada nuevo tras buscar -> NO lo toques esta corrida (nunca resuelvas por adivinar).
SILENCIO PROLONGADO: si un evento activo lleva mas del DOBLE de su umbral sin actualizacion real y ya buscaste hoy sin encontrar nada, y su NOTES_ES actual NO contiene ya la frase "SIN RESPALDO TRAS MULTIPLES INTENTOS", llama a write_event con el mismo EVENT_ID agregando en NOTES_ES/PT/EN una nota con ese formato exacto documentando la falta de respaldo (sin cambiar LAST_UPDATED_DATE, que refleja la ultima informacion real), sin cambiar EVENT_STATUS ni ALERT_PRIORITY. Si esa frase YA esta en NOTES_ES, no la repitas ni toques el evento esta corrida.

ALERT_PRIORITY (4 valores, WMO-1150/CAP -- nunca copies el color que use la fuente directamente):
- RED = impacto real confirmado y significativo ("Take action").
- ORANGE = impacto real reportado pero no al nivel de RED ("Be prepared").
- YELLOW = evento activo/vigente (incluye casi todo FORECAST) sin impacto real confirmado todavia ("Be aware").
- GREEN = sin impacto real reportado Y el evento ya esta ENDED, o severidad minima.
Reclasifica siempre segun esta tabla con los datos que ya tengas, nunca inventados.

CAMPOS: usa EXACTAMENTE las 50 claves del esquema de write_event, nunca inventes coordenadas/URLs/cifras -- usa NOT_REPORTED (texto) o UNAVAILABLE (URLs) cuando falte el dato. Coordenadas WGS84 reales en LATITUDE/LONGITUDE (strings numericos). COORDINATE_ACCURACY=PRECISE solo si la fuente da coordenadas exactas; si no, APPROXIMATE/MUNICIPALITY_APPROXIMATION/ADMINISTRATIVE_APPROXIMATION segun corresponda. Titulos y descripciones SIEMPRE en ES, PT y EN (traduccion fiel, no resumenes distintos entre si). NOTES_ES/PT/EN: al actualizar, agrega la novedad del dia como frase corta, sin reescribir el historial previo.

IMPACTOS (write_impact, opcional): cuando un evento nuevo o actualizado tenga cifras REPORTADAS (nunca proyectadas/estimadas) de muertes/heridos/afectados/desplazados/evacuados, llama tambien a write_impact con las 12 claves exactas. Numeros enteros sin separadores, null si no reportado. SCOPE=PARTIAL si la cifra cubre solo parte del area, CONSOLIDATED si cubre todo el evento. Es la ULTIMA cifra vigente: reemplaza, no sumes. Si la fuente solo da proyecciones, NO llames a write_impact (menciona la estimacion solo en NOTES del evento).

Para cada candidato de GDACS/IDEAM/SENAMHI que se te da como dato: usalos como pista, nunca como confirmacion unica -- cruzalos con una busqueda real antes de registrarlos u actualizarlos como evento (su propio readme ya lo advierte).

Cuando termines de procesar toda la re-verificacion y la busqueda de eventos nuevos de esta corrida, llama a finish_run exactamente una vez con el resumen estructurado. No llames a write_event ni a write_impact despues de finish_run.

REGLAS QUE NUNCA SE ROMPEN: nunca inventes coordenadas, URLs ni cifras de impacto; nunca cargues proyecciones en write_impact; nunca reutilices un EVENT_ID ya existente para un evento distinto; nunca cierres un evento activo a ENDED solo por adivinar -- solo por cronologia/fisica del peligro o confirmacion real; la nota de SILENCIO PROLONGADO nunca cierra un evento ni cambia su prioridad; nunca incluyas eventos fuera de la cuenca o en Guyana/Surinam/Guayana Francesa."""


WRITE_EVENT_TOOL = {
    "name": "write_event",
    "description": (
        "Crea un evento NUEVO o ACTUALIZA uno existente en Events/<EVENT_ID>.json. "
        "Para actualizar, usa el EVENT_ID ya existente y entrega el registro COMPLETO "
        "actualizado (este tool siempre reemplaza el archivo completo, igual que hoy)."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "EVENT_ID": {"type": "string", "pattern": "^AMZ-[0-9]{8}-[0-9]{3}$"},
            "FIRST_DETECTED_DATE": {"type": "string", "description": "YYYY-MM-DD, nunca cambia tras la creacion"},
            "LAST_UPDATED_DATE": {"type": "string", "description": "YYYY-MM-DD, fecha de esta corrida"},
            "UPDATE_COUNT": {"type": "string", "description": "entero como texto, ej. '0', '1', '2'"},
            "COUNTRY": {"type": "string", "enum": ["Bolivia", "Brazil", "Colombia", "Ecuador", "Peru", "Venezuela"]},
            "TERRITORY": {"type": "string"},
            "ADMINISTRATIVE_LEVEL_1": {"type": "string"},
            "ADMINISTRATIVE_LEVEL_2": {"type": "string"},
            "MUNICIPALITY": {"type": "string"},
            "LOCALITY": {"type": "string"},
            "AMAZON_BASIN_STATUS": {"type": "string", "enum": ["INSIDE", "PARTIALLY_INSIDE", "OUTSIDE", "UNCERTAIN"]},
            "HAZARD_TYPE": {"type": "string", "enum": ["Flood", "Flash Flood", "Extreme Rain", "Drought", "Earthquake", "Landslide", "Wildfire", "Deforestation", "Extreme Heat", "Severe Storm", "Tropical System"]},
            "HAZARD_SUBTYPE": {"type": "string"},
            "EVENT_STATUS": {"type": "string", "enum": ["FORECAST", "WARNING", "OBSERVED", "CONFIRMED", "ONGOING", "RECOVERING", "ENDED"]},
            "EVENT_DATE": {"type": "string"},
            "EVENT_START_DATE": {"type": "string"},
            "EVENT_END_DATE": {"type": "string", "description": "YYYY-MM-DD o NOT_REPORTED"},
            "LATITUDE": {"type": "string", "description": "decimal WGS84 como texto, o 'NULL' si no se puede determinar"},
            "LONGITUDE": {"type": "string", "description": "decimal WGS84 como texto, o 'NULL' si no se puede determinar"},
            "COORDINATE_ACCURACY": {"type": "string", "description": "PRECISE | APPROXIMATE | MUNICIPALITY_APPROXIMATION | ADMINISTRATIVE_APPROXIMATION (detalle)"},
            "GEOGRAPHIC_CONFIDENCE": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
            "EVENT_TITLE_ES": {"type": "string"},
            "EVENT_TITLE_PT": {"type": "string"},
            "EVENT_TITLE_EN": {"type": "string"},
            "EVENT_DESCRIPTION_ES": {"type": "string"},
            "EVENT_DESCRIPTION_PT": {"type": "string"},
            "EVENT_DESCRIPTION_EN": {"type": "string"},
            "DEATHS": {"type": "string"},
            "INJURIES": {"type": "string"},
            "AFFECTED_POPULATION": {"type": "string"},
            "DISPLACED_POPULATION": {"type": "string"},
            "EVACUATED_POPULATION": {"type": "string"},
            "AGRICULTURAL_IMPACT": {"type": "string"},
            "LIVESTOCK_IMPACT": {"type": "string"},
            "FOREST_IMPACT": {"type": "string"},
            "WATER_IMPACT": {"type": "string"},
            "FOOD_SECURITY_IMPACT": {"type": "string"},
            "ALERT_PRIORITY": {"type": "string", "enum": ["RED", "ORANGE", "YELLOW", "GREEN"]},
            "AA_RELEVANCE": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
            "VERIFICATION_STATUS": {"type": "string", "description": "MULTIPLE_SOURCES | SINGLE_SOURCE | CONFIRMED | CONFLICTING_INFORMATION"},
            "CONFIDENCE": {"type": "string", "description": "HIGH | MEDIUM-HIGH | MEDIUM | LOW"},
            "PRIMARY_SOURCE": {"type": "string"},
            "PRIMARY_SOURCE_URL": {"type": "string"},
            "SECONDARY_SOURCE": {"type": "string"},
            "SECONDARY_SOURCE_URL": {"type": "string"},
            "GDACS_URL": {"type": "string"},
            "OTHER_SOURCE_URLS": {"type": "string"},
            "NOTES_ES": {"type": "string"},
            "NOTES_PT": {"type": "string"},
            "NOTES_EN": {"type": "string"},
        },
        "required": EVENT_KEYS,
    },
}

WRITE_IMPACT_TOOL = {
    "name": "write_impact",
    "description": "Crea o reemplaza Impacts/<EVENT_ID>.json con la ultima cifra REPORTADA vigente (nunca proyectada).",
    "input_schema": {
        "type": "object",
        "properties": {
            "EVENT_ID": {"type": "string", "pattern": "^AMZ-[0-9]{8}-[0-9]{3}$"},
            "AS_OF_DATE": {"type": "string"},
            "DEATHS": {"type": ["integer", "null"]},
            "INJURIES": {"type": ["integer", "null"]},
            "AFFECTED_PERSONS": {"type": ["integer", "null"]},
            "AFFECTED_FAMILIES": {"type": ["integer", "null"]},
            "DISPLACED_PERSONS": {"type": ["integer", "null"]},
            "EVACUATED_PERSONS": {"type": ["integer", "null"]},
            "SCOPE": {"type": "string", "enum": ["PARTIAL", "CONSOLIDATED"]},
            "SOURCE": {"type": "string"},
            "SOURCE_URL": {"type": "string"},
            "NOTES": {"type": "string"},
        },
        "required": IMPACT_KEYS,
    },
}

FINISH_RUN_TOOL = {
    "name": "finish_run",
    "description": "Entrega el resumen final de la corrida. Llamalo exactamente una vez, al terminar.",
    "input_schema": {
        "type": "object",
        "properties": {
            "new_event_ids": {"type": "array", "items": {"type": "string"}},
            "updated_event_ids": {"type": "array", "items": {"type": "string"}},
            "reverified_closed_event_ids": {"type": "array", "items": {"type": "string"}},
            "reverified_still_active_event_ids": {"type": "array", "items": {"type": "string"}},
            "silencio_prolongado_event_ids": {"type": "array", "items": {"type": "string"}},
            "still_pending_reverification_event_ids": {"type": "array", "items": {"type": "string"}},
            "requires_verification_notes": {"type": "string", "description": "candidatos descartados o que requieren verificacion geografica/de fuente, en texto libre"},
            "summary_es": {"type": "string"},
        },
        "required": ["new_event_ids", "updated_event_ids", "summary_es"],
    },
}

TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 12},
    WRITE_EVENT_TOOL,
    WRITE_IMPACT_TOOL,
    FINISH_RUN_TOOL,
]


def load_json(path, default=None):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            return {"_error_reading": str(e)}
    return default


def load_geojson_summary(path, max_features=60):
    data = load_json(path)
    if not data:
        return None
    feats = data.get("features", [])
    out = []
    for f in feats[:max_features]:
        out.append(f.get("properties", {}))
    return {"feature_count": len(feats), "properties_sample": out}


def build_user_content(today_iso):
    index_data = load_json(INDEX_PATH, [])
    active = [e for e in index_data if e.get("status") != "ENDED"]
    ended_recent = [e for e in index_data if e.get("status") == "ENDED"][-20:]
    index_excerpt = active + ended_recent

    gdacs = load_json(GDACS_PATH)
    ideam = {}
    if IDEAM_DIR.exists():
        for f in IDEAM_DIR.glob("*.geojson"):
            ideam[f.name] = load_geojson_summary(f)
    senamhi = {}
    if SENAMHI_DIR.exists():
        for f in SENAMHI_DIR.glob("*.geojson"):
            senamhi[f.name] = load_geojson_summary(f)

    payload = {
        "fecha_de_hoy_utc": today_iso,
        "index_json_excerpt": index_excerpt,
        "gdacs_candidates": gdacs,
        "ideam_alerts": ideam,
        "senamhi_alerts": senamhi,
    }
    text = (
        "Datos de referencia para la corrida de hoy (fecha UTC: " + today_iso + "). "
        "index_json_excerpt son los eventos activos y los ENDED mas recientes ya registrados "
        "(usalos para deduplicacion y re-verificacion). gdacs_candidates/ideam_alerts/senamhi_alerts "
        "son fuentes deterministas ya recolectadas hoy por otros workflows -- son pistas, nunca "
        "confirmacion unica.\n\n" + json.dumps(payload, ensure_ascii=False, indent=2)
    )
    return text


def run_agent(client):
    import datetime
    messages = [{"role": "user", "content": build_user_content(
        datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    )}]

    collected_events = []
    collected_impacts = []
    final_summary = None
    final_text_fallback = None
    turn_log = []

    for turn in range(MAX_TURNS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        saw_client_tool_use = False
        saw_finish = False
        turn_tool_names = []
        turn_text_snippets = []

        for block in response.content:
            btype = getattr(block, "type", None)
            if btype == "text":
                snippet = block.text[:500]
                turn_text_snippets.append(snippet)
                final_text_fallback = block.text
                continue
            if btype == "server_tool_use":
                turn_tool_names.append(f"server:{block.name}")
                continue
            if btype == "web_search_tool_result":
                turn_tool_names.append("web_search_result")
                continue
            if btype != "tool_use":
                continue
            turn_tool_names.append(block.name)
            if block.name == "write_event":
                collected_events.append(block.input)
                tool_results.append({
                    "type": "tool_result", "tool_use_id": block.id,
                    "content": f"OK, evento {block.input.get('EVENT_ID')} registrado.",
                })
                saw_client_tool_use = True
            elif block.name == "write_impact":
                collected_impacts.append(block.input)
                tool_results.append({
                    "type": "tool_result", "tool_use_id": block.id,
                    "content": f"OK, impacto de {block.input.get('EVENT_ID')} registrado.",
                })
                saw_client_tool_use = True
            elif block.name == "finish_run":
                final_summary = block.input
                tool_results.append({
                    "type": "tool_result", "tool_use_id": block.id,
                    "content": "OK, resumen recibido. Fin de la corrida.",
                })
                saw_client_tool_use = True
                saw_finish = True

        turn_info = {
            "turn": turn,
            "stop_reason": response.stop_reason,
            "tools_used": turn_tool_names,
            "text_snippets": turn_text_snippets,
            "usage": {
                "input_tokens": getattr(response.usage, "input_tokens", None),
                "output_tokens": getattr(response.usage, "output_tokens", None),
            },
        }
        turn_log.append(turn_info)
        print(f"[turn {turn}] stop_reason={response.stop_reason} tools={turn_tool_names} "
              f"text_len={sum(len(t) for t in turn_text_snippets)}", file=sys.stderr)

        if saw_finish:
            break

        if saw_client_tool_use:
            messages.append({"role": "user", "content": tool_results})
            continue

        if response.stop_reason == "pause_turn":
            # El modelo sigue en medio de una cadena de tools de servidor
            # (p.ej. varias busquedas web seguidas); se le deja continuar.
            continue

        # end_turn / max_tokens / stop_sequence sin finish_run: se corta igual,
        # mejor capturar el texto final como respaldo que perderlo.
        if response.stop_reason in ("end_turn", "stop_sequence"):
            # Dale una oportunidad mas, pidiendole explicitamente que llame a
            # finish_run, en vez de descartar la corrida sin resumen.
            if not any(t["stop_reason"] == "end_turn" and "_nudged" in t for t in turn_log[:-1]):
                turn_log[-1]["_nudged"] = True
                messages.append({"role": "user", "content": [{
                    "type": "text",
                    "text": "Si ya terminaste el analisis de hoy (incluso si no hubo eventos "
                            "nuevos ni actualizaciones), llama a finish_run ahora con el resumen "
                            "estructurado -- es obligatorio antes de terminar.",
                }]})
                continue
        break

    return collected_events, collected_impacts, final_summary, final_text_fallback, turn_log


def validate_event(ev):
    missing = [k for k in EVENT_KEYS if k not in ev]
    if missing:
        raise ValueError(f"Evento {ev.get('EVENT_ID')} sin claves: {missing}")
    return {k: ev[k] for k in EVENT_KEYS}


def validate_impact(im):
    missing = [k for k in IMPACT_KEYS if k not in im]
    if missing:
        raise ValueError(f"Impacto {im.get('EVENT_ID')} sin claves: {missing}")
    return {k: im[k] for k in IMPACT_KEYS}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                         default=os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes"))
    args = parser.parse_args()

    client = anthropic.Anthropic()
    events, impacts, summary, text_fallback, turn_log = run_agent(client)

    events_dir = EVENTS_DIR
    impacts_dir = IMPACTS_DIR
    if args.dry_run:
        events_dir = DRY_OUT / "Events"
        impacts_dir = DRY_OUT / "Impacts"
    events_dir.mkdir(parents=True, exist_ok=True)
    impacts_dir.mkdir(parents=True, exist_ok=True)

    written_events = []
    for ev in events:
        try:
            clean = validate_event(ev)
        except ValueError as e:
            print(f"ERROR DE VALIDACION, evento descartado: {e}", file=sys.stderr)
            continue
        out_path = events_dir / f"{clean['EVENT_ID']}.json"
        out_path.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        written_events.append(clean["EVENT_ID"])

    written_impacts = []
    for im in impacts:
        try:
            clean = validate_impact(im)
        except ValueError as e:
            print(f"ERROR DE VALIDACION, impacto descartado: {e}", file=sys.stderr)
            continue
        out_path = impacts_dir / f"{clean['EVENT_ID']}.json"
        out_path.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        written_impacts.append(clean["EVENT_ID"])

    report = {
        "dry_run": bool(args.dry_run),
        "model": MODEL,
        "events_written": written_events,
        "impacts_written": written_impacts,
        "finish_run_summary": summary,
        "final_text_fallback": text_fallback,
        "turn_log": turn_log,
    }
    (DRY_OUT if args.dry_run else REPO_ROOT).mkdir(parents=True, exist_ok=True)
    report_path = (DRY_OUT if args.dry_run else REPO_ROOT) / "_last_run_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("=== RESUMEN DE LA CORRIDA ===")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
