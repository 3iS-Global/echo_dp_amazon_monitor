#!/usr/bin/env python3
"""
PRISMA Amazonia -- Alertas tempranas de SENAMHI (Peru)

Autor original: Jerson -- Information Management and GIS Specialist
Portafolio: https://jachicanoy.github.io/

Consulta la API publica del Observatorio Nacional del Tiempo, Agua y Clima
del SENAMHI (servicios.senamhi.gob.pe/api) y los servicios OGC de IDESEP
(idesep.senamhi.gob.pe/geoserver), recorta todo a la cuenca amazonica
(amazon_basin_project.geojson) y escribe GeoJSON listos para el visor.
100% determinista: no llama a ningun modelo de IA ni tiene costo de tokens.

Mismo modelo que IDEAM (Progreso 6): son AVISOS OFICIALES de amenaza, no
eventos confirmados del monitor. Este script NUNCA escribe en Events/ ni en
Impacts/ y nunca crea ni actualiza un Event_ID. Las salidas se reescriben
completas cada corrida (instantanea, sin historial); un dia sin avisos da
capas vacias, lo cual es normal.

Capas:
  1. Avisos hidrologicos  -- /api/hydrology/warnings. Un punto por estacion
     hidrometrica con aviso vigente (rio, nivel, plazo, vigencia). Se
     conservan solo las estaciones dentro de la cuenca.
  2. Avisos meteorologicos -- /api/risks/weather-warnings (lista) y
     /api/risks/weather-warnings/{id} (detalle con un mapa por dia). Para
     cada aviso Vigente o Emitido se toma el mapa del dia de hoy (hora de
     Lima) o, si el aviso aun no empieza, su primer mapa. La geometria se
     descarga del WFS de IDESEP (URL que entrega la propia API en
     maps[].downloads.geojson), se descarta el "Nivel 1" (sin aviso), se
     recorta a la cuenca y se simplifica para el navegador.

Niveles SENAMHI -> escala comun del visor (igual que IDEAM):
  4 Extrema -> Alto (actuar) · 3 Fuerte -> Medio (prepararse) ·
  2 Moderada -> Bajo (estar informado)

Salidas (SENAMHI_Alerts/, se sobrescriben completas cada corrida):
  - hidrologia.geojson
  - avisos_meteorologicos.geojson
  - meta.json  (hora de corrida, conteos, fuentes)

Si la API cambia de forma, el script termina con error y el workflow NO
hace commit. Si el servidor no es alcanzable (30-11-2026: los runners de
GitHub reciben timeout de conexion; desde Colombia responde de inmediato,
lo que indica un filtro por IP de origen), el script emite un aviso
(::warning::) y termina sin escribir nada: las capas anteriores quedan
intactas y el visor muestra su antiguedad.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union

API = "https://servicios.senamhi.gob.pe/api"
OBSERVATORIO = "https://observatorio.senamhi.gob.pe"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "SENAMHI_Alerts")
BASIN_PATH = os.path.join(REPO_ROOT, "amazon_basin_project.geojson")

HEADERS = {
    "User-Agent": "PRISMA-Amazonia-monitor/1.0 (+https://github.com/3iS-Global/echo_dp_amazon_monitor)",
    "Accept": "application/json",
}
LIMA = timezone(timedelta(hours=-5))  # Peru no usa horario de verano
SIMPLIFY_DEG = 0.005   # ~500 m: suficiente para un mapa regional
COORD_DECIMALS = 4

TIER = {4: "ALTO", 3: "MEDIO", 2: "BAJO"}


def log(msg):
    print(msg, file=sys.stderr)


def http_json(url, retries=2, timeout=25):
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            log(f"  [aviso] intento {attempt}/{retries} fallo para {url.split('?')[0]}: {e}")
            time.sleep(3 * attempt)
    raise RuntimeError(f"No se pudo descargar {url.split('?')[0]}: {last}")


def api_data(path):
    payload = http_json(f"{API}/{path}")
    if not isinstance(payload, dict) or "data" not in payload:
        raise RuntimeError(f"Respuesta inesperada de {path}: falta 'data'")
    return payload["data"]


def load_basin():
    with open(BASIN_PATH, "r", encoding="utf-8") as f:
        gj = json.load(f)
    geoms = [shape(ft["geometry"]) for ft in gj.get("features", [])] if gj.get("type") == "FeatureCollection" else [shape(gj)]
    basin = unary_union(geoms)
    return basin.buffer(0)


def round_coords(obj):
    if isinstance(obj, float):
        return round(obj, COORD_DECIMALS)
    if isinstance(obj, (list, tuple)):
        return [round_coords(x) for x in obj]
    return obj


def level_info(level):
    level = level or {}
    code = level.get("code")
    try:
        code = int(code)
    except (TypeError, ValueError):
        code = None
    return {
        "NIVEL_COD": code,
        "NIVEL_SENAMHI": level.get("name") or "",
        "NIVEL_COMUN": TIER.get(code, ""),
        "COLOR": level.get("colorBackground") or "",
    }


# ---------------------------------------------------------------------------
# 1. Avisos hidrologicos (puntos por estacion)
# ---------------------------------------------------------------------------

def fetch_hidrologia(basin):
    data = api_data("hydrology/warnings")
    feats, fuera = [], 0
    for w in data:
        try:
            lat, lon = float(w["latitude"]), float(w["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not basin.contains(Point(lon, lat)):
            fuera += 1
            continue
        props = {
            "ID": w.get("id"),
            "NUMERO": w.get("number"),
            "TITULO": (w.get("title") or "").strip(),
            "ESTADO": w.get("status") or "",
            "RIO": (w.get("waterBody") or "").strip(),
            "ESTACION": (w.get("stationName") or "").strip(),
            "DEPARTAMENTO": (w.get("department") or "").strip(),
            "PLAZO": w.get("term") or "",
            "INICIO": w.get("startDate") or "",
            "FIN": w.get("endDate") or "",
            "EMISION": w.get("emissionDate") or "",
            "FUENTE": "SENAMHI - Avisos hidrologicos",
            "FUENTE_URL": OBSERVATORIO,
        }
        props.update(level_info(w.get("level")))
        feats.append({
            "type": "Feature",
            "properties": props,
            "geometry": {"type": "Point", "coordinates": [round(lon, COORD_DECIMALS), round(lat, COORD_DECIMALS)]},
        })
    log(f"  hidrologia: {len(data)} avisos vigentes en Peru, {len(feats)} en la cuenca, {fuera} fuera")
    return {"type": "FeatureCollection", "features": feats}, len(data)


# ---------------------------------------------------------------------------
# 2. Avisos meteorologicos (poligonos por nivel)
# ---------------------------------------------------------------------------

def map_date(feature_collection):
    """Fecha (Lima) del mapa, leida de fech_ini (UTC) del primer poligono."""
    for ft in feature_collection.get("features", []):
        raw = (ft.get("properties") or {}).get("fech_ini")
        if raw:
            try:
                dt = datetime.strptime(raw.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                return dt.astimezone(LIMA).date()
            except ValueError:
                pass
    return None


def fetch_meteorologicos(basin, today):
    lista = api_data("risks/weather-warnings")
    feats, considerados = [], 0
    for w in lista:
        if w.get("cancelled") or (w.get("status") not in ("Vigente", "Emitido")):
            continue
        considerados += 1
        det = api_data(f"risks/weather-warnings/{w['id']}")
        ww = det.get("weatherWarning") or {}
        maps = [m for m in (ww.get("maps") or []) if not m.get("cancelled") and (m.get("downloads") or {}).get("geojson")]
        if not maps:
            continue
        # Descarga los mapas en orden y se queda con el de hoy; si el aviso
        # aun no empieza (Emitido), con el primero.
        elegido, gj_elegido, fecha_elegida = None, None, None
        for m in sorted(maps, key=lambda m: m.get("mapNumber") or 0):
            gj = http_json(m["downloads"]["geojson"], timeout=120, retries=3)
            fecha = map_date(gj)
            if elegido is None:
                elegido, gj_elegido, fecha_elegida = m, gj, fecha
            if fecha == today:
                elegido, gj_elegido, fecha_elegida = m, gj, fecha
                break
            if fecha and fecha > today:
                break
        # Une los poligonos de cada nivel (2-4), recorta y simplifica.
        por_nivel = {}
        for ft in gj_elegido.get("features", []):
            nivel_txt = str((ft.get("properties") or {}).get("nivel") or "")
            try:
                code = int(nivel_txt.split()[-1])
            except (ValueError, IndexError):
                continue
            if code < 2:
                continue  # Nivel 1 = sin aviso
            por_nivel.setdefault(code, []).append(shape(ft["geometry"]).buffer(0))
        for code, geoms in sorted(por_nivel.items()):
            g = unary_union(geoms).intersection(basin)
            if g.is_empty:
                continue
            g = g.simplify(SIMPLIFY_DEG, preserve_topology=True)
            if g.is_empty:
                continue
            nivel_api = next((l for l in det.get("legends") or [] if l.get("code") == code), {"code": code})
            props = {
                "ID": ww.get("id"),
                "NUMERO": ww.get("number"),
                "TITULO": (ww.get("title") or "").strip(),
                "DESCRIPCION": (ww.get("description") or "").strip(),
                "ESTADO": ww.get("status") or "",
                "INICIO": ww.get("startDate") or "",
                "FIN": ww.get("endDate") or "",
                "EMISION": ww.get("emissionDate") or "",
                "MAPA_FECHA": fecha_elegida.isoformat() if fecha_elegida else "",
                "MAPA_DESCRIPCION": (elegido.get("description") or "").strip(),
                "FUENTE": "SENAMHI - Avisos meteorologicos",
                "FUENTE_URL": OBSERVATORIO,
            }
            props.update(level_info(nivel_api))
            geom = mapping(g)
            geom = {"type": geom["type"], "coordinates": round_coords(geom["coordinates"])}
            feats.append({"type": "Feature", "properties": props, "geometry": geom})
        time.sleep(0.5)  # cortesia con el servidor
    avisos_en_cuenca = len({f["properties"]["ID"] for f in feats})
    log(f"  meteorologicos: {considerados} avisos vigentes/emitidos, {avisos_en_cuenca} con area en la cuenca ({len(feats)} poligonos)")
    return {"type": "FeatureCollection", "features": feats}, considerados, avisos_en_cuenca


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        http_json(f"{API}/common/departments", retries=2, timeout=25)
    except RuntimeError as e:
        print(f"::warning title=SENAMHI no alcanzable::{e}. Se conservan las capas anteriores.")
        log("Servidor del SENAMHI no alcanzable desde este entorno; no se escribe nada.")
        return
    basin = load_basin()
    today = datetime.now(LIMA).date()
    log(f"Fecha de referencia (Lima): {today.isoformat()}")

    log("Avisos hidrologicos...")
    hidro, hidro_total = fetch_hidrologia(basin)
    log("Avisos meteorologicos...")
    meteo, meteo_total, meteo_cuenca = fetch_meteorologicos(basin, today)

    # Solo se escribe si ambas consultas terminaron: si algo fallo antes,
    # se conserva la instantanea anterior.
    write_json(os.path.join(OUT_DIR, "hidrologia.geojson"), hidro)
    write_json(os.path.join(OUT_DIR, "avisos_meteorologicos.geojson"), meteo)
    write_json(os.path.join(OUT_DIR, "meta.json"), {
        "last_run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "SENAMHI - Observatorio Nacional del Tiempo, Agua y Clima (servicios.senamhi.gob.pe/api; idesep.senamhi.gob.pe)",
        "note": "Avisos oficiales de amenaza recortados a la cuenca amazonica. No son eventos confirmados del monitor.",
        "counts": {
            "hidrologia": len(hidro["features"]),
            "hidrologia_peru": hidro_total,
            "avisos_meteorologicos": meteo_cuenca,
            "avisos_meteorologicos_peru": meteo_total,
        },
    })
    log("Listo.")


if __name__ == "__main__":
    main()
