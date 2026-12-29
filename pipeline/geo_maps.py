#!/usr/bin/env python3
"""Resolución gratuita de coordenadas (Catastro OVC / CartoCiudad IGN / OSM),
conversión WGS84 -> UTM y generación de los 4 planos de situación (512x512 JPEG)
usando IGN España (PNOA ortofoto + Mapa Base IGN) sin depender de Google Maps.
"""

from __future__ import annotations

import concurrent.futures
import io
import json
import math
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


USER_AGENT = "tasa-lab-tasaciones/1.0 (local desktop tool)"

TILE_URLS: dict[str, str] = {
    "ign_pnoa": (
        "https://www.ign.es/wmts/pnoa-ma"
        "?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0"
        "&LAYER=OI.OrthoimageCoverage&STYLE=default"
        "&TILEMATRIXSET=GoogleMapsCompatible"
        "&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&FORMAT=image/jpeg"
    ),
    "ign_base": (
        "https://www.ign.es/wmts/ign-base"
        "?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0"
        "&LAYER=IGNBaseTodo&STYLE=default"
        "&TILEMATRIXSET=GoogleMapsCompatible"
        "&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&FORMAT=image/jpeg"
    ),
    "osm": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "esri_world_imagery": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}"
    ),
}

MAP_SPECS: list[dict[str, Any]] = [
    {
        "archivo": "mapa_1_aerea.jpg",
        "descri": "Fotografía aérea",
        "orden": 1,
        "zoom": 18,
        "primary": "ign_pnoa",
        "fallback": "esri_world_imagery",
        "fallback_zoom": 17,
        "attribution": "© IGN PNOA",
    },
    {
        "archivo": "mapa_2_provincia.jpg",
        "descri": "Plano de provincia",
        "orden": 2,
        "zoom": 9,
        "primary": "ign_base",
        "fallback": "osm",
        "fallback_zoom": 9,
        "attribution": "© IGN España",
    },
    {
        "archivo": "mapa_3_municipio.jpg",
        "descri": "Plano de municipio",
        "orden": 3,
        "zoom": 13,
        "primary": "ign_base",
        "fallback": "osm",
        "fallback_zoom": 13,
        "attribution": "© IGN España",
    },
    {
        "archivo": "mapa_4_entorno.jpg",
        "descri": "Plano de entorno",
        "orden": 4,
        "zoom": 16,
        "primary": "ign_base",
        "fallback": "osm",
        "fallback_zoom": 16,
        "attribution": "© IGN España",
    },
]

_MGRS_BANDS = "CDEFGHJKLMNPQRSTUVWX"


def _is_valid_spain_coord(lat: float, lon: float) -> bool:
    return 27.0 <= lat <= 44.5 and -19.0 <= lon <= 5.0


def latlon_to_utm(lat: float, lon: float) -> dict[str, str]:
    """Convierte coordenadas geográficas WGS84 (EPSG:4326) a UTM + banda MGRS."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996

    huso = int((lon + 180.0) // 6.0) + 1
    huso = max(1, min(60, huso))
    lon0 = math.radians((huso - 1) * 6 - 180 + 3)

    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)

    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    tan_lat = math.tan(lat_rad)

    n = a / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
    t = tan_lat * tan_lat
    c = ep2 * cos_lat * cos_lat
    a_coeff = cos_lat * (lon_rad - lon0)

    e4 = e2 * e2
    e6 = e4 * e2
    m = a * (
        (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0) * lat_rad
        - (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0) * math.sin(2.0 * lat_rad)
        + (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0) * math.sin(4.0 * lat_rad)
        - (35.0 * e6 / 3072.0) * math.sin(6.0 * lat_rad)
    )

    x = (
        k0
        * n
        * (
            a_coeff
            + (1.0 - t + c) * (a_coeff ** 3) / 6.0
            + (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * ep2) * (a_coeff ** 5) / 120.0
        )
        + 500000.0
    )
    y = k0 * (
        m
        + n
        * tan_lat
        * (
            (a_coeff ** 2) / 2.0
            + (5.0 - t + 9.0 * c + 4.0 * c * c) * (a_coeff ** 4) / 24.0
            + (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * ep2) * (a_coeff ** 6) / 720.0
        )
    )
    if lat < 0.0:
        y += 10000000.0

    band_idx = max(0, min(len(_MGRS_BANDS) - 1, int((lat + 80.0) // 8.0)))
    zona = _MGRS_BANDS[band_idx]

    return {
        "datum": "4326",
        "huso": str(huso),
        "zona": zona,
        "xutm": f"{x:.4f}",
        "yutm": f"{y:.4f}",
        "lat_str": f"{lat:.7f}",
        "lon_str": f"{lon:.7f}",
    }


def build_address_query(encargo: dict[str, Any]) -> str:
    """Compone una consulta de dirección limpia desde los campos `encargo` de `inspect_tas`."""
    if not encargo:
        return ""
    tipovia = str(encargo.get("TIPOCALLE") or "").strip()
    calle = str(encargo.get("CALLE") or "").strip()
    num = str(encargo.get("DATO1") or "").strip()
    codpos = str(encargo.get("CODPOS") or "").strip()
    local = str(encargo.get("LOCAL") or "").strip()

    street_part = " ".join(p for p in (tipovia, calle, num) if p).strip()
    city_part = " ".join(p for p in (codpos, local) if p).strip()
    return ", ".join(p for p in (street_part, city_part) if p).strip()


def _http_get(url: str, timeout: float = 10.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _resolve_via_catastro(ref_catastral: str, timeout: float) -> dict[str, Any] | None:
    rc = re.sub(r"[^A-Za-z0-9]", "", ref_catastral or "").upper()
    if len(rc) < 14:
        return None
    rc14 = rc[:14]
    url = (
        "https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/"
        "OVCCoordenadas.asmx/Consulta_CPMRC"
        f"?Provincia=&Municipio=&SRS=EPSG:4326&RC={urllib.parse.quote(rc14)}"
    )
    raw = _http_get(url, timeout=timeout)
    root = ET.fromstring(raw)

    xcen = ycen = ldt = None
    cuerr = 0
    for el in root.iter():
        tag = _local_tag(el.tag)
        txt = (el.text or "").strip()
        if tag == "cuerr" and txt.isdigit():
            cuerr = int(txt)
        elif tag == "xcen" and txt and xcen is None:
            xcen = txt
        elif tag == "ycen" and txt and ycen is None:
            ycen = txt
        elif tag == "ldt" and txt and ldt is None:
            ldt = txt

    if cuerr != 0 or not xcen or not ycen:
        return None
    lon = float(xcen)
    lat = float(ycen)
    if not _is_valid_spain_coord(lat, lon):
        return None
    return {
        "lat": lat,
        "lon": lon,
        "source": "catastro_ovc",
        "source_label": "Catastro (OVC)",
        "label": ldt or rc14,
        **latlon_to_utm(lat, lon),
    }


def _resolve_via_cartociudad(address_query: str, timeout: float) -> dict[str, Any] | None:
    q = (address_query or "").strip()
    if not q:
        return None
    queries = [q]
    q_no_cp = re.sub(r"\b\d{5}\b\s*", "", q).strip()
    q_no_cp = re.sub(r",\s*,", ",", q_no_cp).strip(" ,")
    if q_no_cp and q_no_cp.lower() != q.lower():
        queries.append(q_no_cp)

    for cand_q in queries:
        url = f"https://www.cartociudad.es/geocoder/api/geocoder/findJsonp?q={urllib.parse.quote(cand_q)}"
        text = _http_get(url, timeout=timeout).decode("utf-8", errors="replace").strip()
        # Strip JSONP wrapper: callback({...})
        if text.startswith("callback("):
            text = text[len("callback(") :]
        text = re.sub(r"\)\s*;?\s*$", "", text).strip()
        data = json.loads(text)
        if not isinstance(data, dict):
            continue
        lat_raw = data.get("lat")
        lng_raw = data.get("lng")
        if lat_raw is None or lng_raw is None:
            continue
        lat = float(lat_raw)
        lon = float(lng_raw)
        if not _is_valid_spain_coord(lat, lon):
            continue
        addr = str(data.get("address") or "").strip()
        portal = str(data.get("portalNumber") or "").strip()
        muni = str(data.get("muni") or "").strip()
        prov = str(data.get("province") or "").strip()
        left = " ".join(p for p in (addr, portal) if p).strip()
        right = " ".join(
            p for p in (muni, f"({prov})" if prov and prov.lower() != muni.lower() else "") if p
        ).strip()
        label = ", ".join(p for p in (left, right) if p).strip() or cand_q
        return {
            "lat": lat,
            "lon": lon,
            "source": "cartociudad_ign",
            "source_label": "CartoCiudad (IGN)",
            "label": label,
            **latlon_to_utm(lat, lon),
        }
    return None


def _resolve_via_documental(fallback_coords_str: str, address_query: str) -> dict[str, Any] | None:
    nums = re.findall(r"-?\d+(?:\.\d+)?", str(fallback_coords_str or ""))
    if len(nums) < 2:
        return None
    lat = float(nums[0])
    lon = float(nums[1])
    if not _is_valid_spain_coord(lat, lon):
        return None
    return {
        "lat": lat,
        "lon": lon,
        "source": "documental",
        "source_label": "Documentación",
        "label": address_query.strip() or "Coordenadas documentales",
        **latlon_to_utm(lat, lon),
    }


def _resolve_via_nominatim(address_query: str, timeout: float) -> dict[str, Any] | None:
    q = (address_query or "").strip()
    if not q:
        return None
    url = (
        "https://nominatim.openstreetmap.org/search"
        f"?format=json&limit=1&countrycodes=es&q={urllib.parse.quote(q)}"
    )
    data = json.loads(_http_get(url, timeout=timeout).decode("utf-8", errors="replace"))
    if not isinstance(data, list) or not data:
        return None
    first = data[0]
    lat = float(first["lat"])
    lon = float(first["lon"])
    if not _is_valid_spain_coord(lat, lon):
        return None
    return {
        "lat": lat,
        "lon": lon,
        "source": "nominatim_osm",
        "source_label": "OpenStreetMap",
        "label": str(first.get("display_name") or q),
        **latlon_to_utm(lat, lon),
    }


def resolve_coordinates(
    ref_catastral: str = "",
    address_query: str = "",
    fallback_coords_str: str = "",
    timeout: float = 10.0,
) -> dict[str, Any] | None:
    """Resuelve `(lat, lon)` + campos UTM en orden: Catastro OVC -> CartoCiudad IGN -> Documental -> Nominatim."""
    attempts = (
        lambda: _resolve_via_catastro(ref_catastral, timeout=timeout),
        lambda: _resolve_via_cartociudad(address_query, timeout=timeout),
        lambda: _resolve_via_documental(fallback_coords_str, address_query),
        lambda: _resolve_via_nominatim(address_query, timeout=timeout),
    )
    for fn in attempts:
        try:
            res = fn()
            if res is not None:
                return res
        except Exception:
            continue
    return None


def _fetch_tile(layer: str, z: int, x: int, y: int, timeout: float = 10.0) -> Image.Image | None:
    n = 1 << z
    if y < 0 or y >= n:
        return None
    x_wrapped = x % n
    url = TILE_URLS[layer].format(z=z, x=x_wrapped, y=y)
    try:
        data = _http_get(url, timeout=timeout)
        if not data or len(data) < 200:
            return None
        with Image.open(io.BytesIO(data)) as im:
            return im.convert("RGB")
    except Exception:
        return None


def _fetch_stitched_map(
    lat: float,
    lon: float,
    z: int,
    size: int,
    primary: str,
    fallback: str,
    timeout: float = 10.0,
) -> tuple[Image.Image, str, int]:
    n = 1 << z
    fx = (lon + 180.0) / 360.0 * n
    fy = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    px = fx * 256.0
    py = fy * 256.0

    left = int(round(px - size / 2.0))
    top = int(round(py - size / 2.0))
    right = left + size
    bottom = top + size

    tx0 = left // 256
    tx1 = (right - 1) // 256
    ty0 = top // 256
    ty1 = (bottom - 1) // 256

    coords = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    canvas = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256), (235, 238, 242))

    def _get_one(tx_ty: tuple[int, int]) -> tuple[int, int, Image.Image | None, str]:
        tx, ty = tx_ty
        im = _fetch_tile(primary, z, tx, ty, timeout=timeout)
        if im is not None:
            return tx, ty, im, primary
        im = _fetch_tile(fallback, z, tx, ty, timeout=timeout)
        if im is not None:
            return tx, ty, im, fallback
        return tx, ty, None, ""

    ok_primary = 0
    ok_fallback = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for tx, ty, im, used in pool.map(_get_one, coords):
            if im is not None:
                canvas.paste(im, ((tx - tx0) * 256, (ty - ty0) * 256))
                if used == primary:
                    ok_primary += 1
                elif used == fallback:
                    ok_fallback += 1

    if ok_primary == 0 and ok_fallback == 0:
        raise RuntimeError(f"No se pudo descargar ningún tile para z={z} ({primary}/{fallback}).")

    crop_box = (left - tx0 * 256, top - ty0 * 256, right - tx0 * 256, bottom - ty0 * 256)
    used_layer = primary if ok_primary >= ok_fallback else fallback
    return canvas.crop(crop_box), used_layer, z


def _draw_pin(base: Image.Image) -> Image.Image:
    """Dibuja una chincheta roja con antialiasing (supersampling 2x) apuntando al centro exacto."""
    w, h = base.size
    scale = 2
    ow, oh = w * scale, h * scale
    overlay = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    cx = (w // 2) * scale
    cy = (h // 2) * scale

    # Sombra suave en el suelo bajo la punta de la chincheta
    draw.ellipse(
        (cx - 10 * scale, cy - 3 * scale, cx + 10 * scale, cy + 4 * scale),
        fill=(0, 0, 0, 85),
    )

    head_cy = cy - 22 * scale
    r = 11 * scale
    outline_w = 2 * scale

    # Contorno blanco (gota exterior)
    ro = r + outline_w
    left_pt = (cx - int(ro * 0.88), head_cy + int(ro * 0.44))
    right_pt = (cx + int(ro * 0.88), head_cy + int(ro * 0.44))
    tip_out = (cx, cy + outline_w)
    draw.polygon([left_pt, right_pt, tip_out], fill=(255, 255, 255, 255))
    draw.ellipse((cx - ro, head_cy - ro, cx + ro, head_cy + ro), fill=(255, 255, 255, 255))

    # Cuerpo rojo (#dc2626)
    left_in = (cx - int(r * 0.88), head_cy + int(r * 0.44))
    right_in = (cx + int(r * 0.88), head_cy + int(r * 0.44))
    tip_in = (cx, cy)
    draw.polygon([left_in, right_in, tip_in], fill=(220, 38, 38, 255))
    draw.ellipse((cx - r, head_cy - r, cx + r, head_cy + r), fill=(220, 38, 38, 255))

    # Punto blanco interior
    ir = int(round(4.5 * scale))
    draw.ellipse((cx - ir, head_cy - ir, cx + ir, head_cy + ir), fill=(255, 255, 255, 255))

    overlay_small = overlay.resize((w, h), Image.Resampling.LANCZOS)
    return Image.alpha_composite(base.convert("RGBA"), overlay_small).convert("RGB")


def _draw_attribution(base: Image.Image, text: str) -> Image.Image:
    if not text:
        return base
    w, h = base.size
    rgba = base.convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 6, 3
    box_x1 = w - 4
    box_y1 = h - 4
    box_x0 = box_x1 - tw - pad_x * 2
    box_y0 = box_y1 - th - pad_y * 2
    draw.rounded_rectangle((box_x0, box_y0, box_x1, box_y1), radius=3, fill=(255, 255, 255, 192))
    draw.text((box_x0 + pad_x, box_y0 + pad_y - bbox[1]), text, fill=(30, 41, 59, 255), font=font)
    return Image.alpha_composite(rgba, overlay).convert("RGB")


def generate_situation_maps(
    lat: float,
    lon: float,
    out_dir: Path | str,
    size: int = 512,
    timeout: float = 10.0,
) -> list[dict[str, Any]]:
    """Genera los 4 planos de situación (512x512 JPEG con chincheta roja) en `out_dir`."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    for spec in MAP_SPECS:
        z = int(spec["zoom"])
        primary = str(spec["primary"])
        fallback = str(spec["fallback"])
        fb_zoom = int(spec.get("fallback_zoom") or z)

        try:
            img, used_layer, used_z = _fetch_stitched_map(
                lat, lon, z, size, primary, fallback, timeout=timeout
            )
        except Exception:
            if fb_zoom != z:
                img, used_layer, used_z = _fetch_stitched_map(
                    lat, lon, fb_zoom, size, fallback, "osm", timeout=timeout
                )
            else:
                raise

        attr = str(spec["attribution"])
        if used_layer == "esri_world_imagery":
            attr = "© Esri World Imagery"
        elif used_layer == "osm":
            attr = "© OpenStreetMap"

        img = _draw_pin(img)
        img = _draw_attribution(img, attr)

        out_path = target_dir / str(spec["archivo"])
        img.save(out_path, format="JPEG", quality=90, optimize=True)

        results.append(
            {
                "archivo": str(spec["archivo"]),
                "ruta_local": out_path.as_posix(),
                "descri": str(spec["descri"]),
                "zoom": used_z,
                "layer": used_layer,
                "orden": int(spec["orden"]),
                "categoria": "mapa",
                "tipo_imagen": 1,
                "clasifica": "PLSIT",
                "portada": 0,
            }
        )
    return results
