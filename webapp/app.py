#!/usr/bin/env python3
"""Backend FastAPI local para operar el pipeline de tasaciones TASA desde el navegador.

Persistencia local en `./output/webapp_jobs/<job_id>/`:
  - `entrada.tas`, `docs/`, `fotos/`, `job_meta.json`, `extraction.json`, `build_report.json`, `resultado.tas`
"""

from __future__ import annotations

import asyncio
import json
import mimetypes
import re
import shutil
import sys
import tempfile
import threading
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "output") not in sys.path:
    sys.path.insert(0, str(ROOT / "output"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from pipeline.inspect_entrada import inspect_tas  # noqa: E402
from pipeline.run_tasacion_completa import (  # noqa: E402
    DEFAULT_MODEL,
    TM_ARBOL_JSON,
    build_tas_from_extraction,
    consolidate_adjuntos,
    extract_expediente,
    generate_job_geo_and_maps,
    normalize_extraction_dict,
)
try:
    from pipeline.testigo_extractor import extract_testigo_from_ad  # noqa: E402
except ImportError:
    extract_testigo_from_ad = None  # type: ignore[assignment]
from pipeline import schemas_completo as sc  # noqa: E402
import tasa_catalogs  # noqa: E402


WEBAPP_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEBAPP_DIR / "static"
JOBS_ROOT = ROOT / "output" / "webapp_jobs"
CATALOGOS_IMAGENES_JSON = ROOT / "output" / "catalogos_imagenes.json"
JOBS_ROOT.mkdir(parents=True, exist_ok=True)


app = FastAPI(title="TASA Lab — Interfaz Web de Tasaciones", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension://.*|https?://(127\.0\.0\.1|localhost)(:\d+)?)$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ============================================================================
# Estado en memoria para streams SSE (sincronizado con persistencia en disco)
# ============================================================================

class _JobStreamState:
    def __init__(self) -> None:
        self.cond = threading.Condition()
        self.events: list[dict[str, Any]] = []
        self.finished: bool = False

    def push(self, event: dict[str, Any], finished: bool = False) -> None:
        with self.cond:
            self.events.append(event)
            if finished:
                self.finished = True
            self.cond.notify_all()


_STREAM_LOCK = threading.Lock()
_JOB_STREAMS: dict[str, _JobStreamState] = {}
_CATALOG_CACHE: dict[str, Any] | None = None


def _get_or_create_stream(job_id: str) -> _JobStreamState:
    with _STREAM_LOCK:
        st = _JOB_STREAMS.get(job_id)
        if st is None:
            st = _JobStreamState()
            _JOB_STREAMS[job_id] = st
        return st


def _safe_filename(name: str, fallback: str = "archivo") -> str:
    base = Path(name or fallback).name
    clean = re.sub(r"[^A-Za-z0-9._\-áéíóúÁÉÍÓÚñÑüÜ ()]", "_", base).strip()
    return clean or fallback


def _job_dir(job_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_\-]{3,80}", job_id):
        raise HTTPException(status_code=400, detail="Identificador de job inválido.")
    return JOBS_ROOT / job_id


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    tmp.replace(path)


def _list_dir_names(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted([p.name for p in folder.iterdir() if p.is_file()], key=lambda s: s.lower())


def _canonical_adjuntos(
    raw_extraction: dict[str, Any],
    doc: sc.BloqueDocumental,
    insp: sc.InspeccionVivienda | sc.InspeccionLocalComercial,
    job_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Normaliza `extraction['adjuntos']` conservando las decisiones del usuario o sintetizándolas para jobs previos."""
    raw_list = raw_extraction.get("adjuntos")
    if isinstance(raw_list, list):
        out: list[dict[str, Any]] = []
        seen_names: set[str] = set()
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            archivo = Path(str(item.get("archivo") or item.get("ruta_local") or "")).name
            if not archivo:
                continue
            key = archivo.lower()
            if key in seen_names:
                continue
            seen_names.add(key)
            ext = Path(archivo).suffix.lower()
            clas_raw = str(item.get("clasifica") or "").strip().upper()
            is_map = item.get("categoria") == "mapa" or (
                clas_raw == "PLSIT" and archivo.lower().startswith("mapa_")
            )
            is_photo = (not is_map) and (
                item.get("categoria") == "foto"
                or int(item.get("tipo_imagen") or 0) == 1
                or ext in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
            )
            if is_map:
                tipo_img = 1
                categoria = "mapa"
                clas_final = clas_raw or "PLSIT"
            elif item.get("tipo_imagen") is not None:
                tipo_img = int(item["tipo_imagen"])
                categoria = "foto" if is_photo else "doc"
                clas_final = clas_raw
            elif is_photo:
                tipo_img = 1
                categoria = "foto"
                clas_final = clas_raw
            else:
                tipo_img = 7 if clas_raw else 0
                categoria = "doc"
                clas_final = clas_raw

            ruta_local = str(item.get("ruta_local") or "").strip()
            if (not ruta_local or not Path(ruta_local).is_file()) and job_dir is not None:
                sub = "mapas" if is_map else ("fotos" if is_photo else "docs")
                cand = job_dir / sub / archivo
                if cand.is_file():
                    ruta_local = cand.as_posix()

            out.append(
                {
                    "archivo": archivo,
                    "ruta_local": ruta_local,
                    "categoria": categoria,
                    "incluir": bool(item.get("incluir", True)),
                    "descri": str(item.get("descri") or Path(archivo).stem).strip(),
                    "tipo_imagen": tipo_img,
                    "clasifica": clas_final,
                    "portada": 1 if (is_photo and int(item.get("portada") or 0) == 1) else 0,
                    "orden": int(item.get("orden") or 0),
                    "unidad_ref": str(item.get("unidad_ref") or "").strip(),
                    "fecnotasim": str(item.get("fecnotasim") or "").strip(),
                }
            )
        # Asegurar máximo 1 portada
        seen_port = False
        for a in out:
            if a["categoria"] == "foto" and a["portada"] == 1:
                if not seen_port:
                    seen_port = True
                else:
                    a["portada"] = 0
                    if a["clasifica"] == "FOTPA":
                        a["clasifica"] = "FOTOS"
        return out

    pdf_paths = sorted((job_dir / "docs").iterdir(), key=lambda p: p.name.lower()) if (job_dir and (job_dir / "docs").is_dir()) else []
    img_paths = sorted((job_dir / "fotos").iterdir(), key=lambda p: p.name.lower()) if (job_dir and (job_dir / "fotos").is_dir()) else []
    return consolidate_adjuntos(doc, insp, pdf_paths=pdf_paths, img_paths=img_paths)


def _canonical_extraction_payload(
    raw_extraction: dict[str, Any],
    entrada_info: dict[str, Any],
    job_dir: Path | None = None,
) -> dict[str, Any]:
    """Devuelve `extraction` en formato canónico v3 para la UI (compatible con `ultimo_resultado.json` v2)."""
    doc, insp, tab, red = normalize_extraction_dict(raw_extraction, entrada_info)
    evidencias = []
    for blk, evs in (("Documental", doc.evidencias), ("Inspección", insp.evidencias), ("Redacción", red.evidencias)):
        for ev in evs:
            evidencias.append({"bloque": blk, "campo": ev.campo, "fuente": ev.fuente, "cita": ev.cita})

    usage = raw_extraction.get("usage") or raw_extraction.get("tokens_y_costes") or {}
    meta = raw_extraction.get("metadata") or {}
    adjuntos = _canonical_adjuntos(raw_extraction, doc, insp, job_dir=job_dir)
    return {
        "timestamp": raw_extraction.get("timestamp") or meta.get("timestamp") or datetime.now().isoformat(),
        "meta_entrada": entrada_info,
        "model": raw_extraction.get("model") or meta.get("model") or "claude-haiku-5-5",
        "effort": raw_extraction.get("effort") or meta.get("effort") or "medium",
        "pdfs_procesados": raw_extraction.get("pdfs_procesados") or meta.get("pdfs_procesados") or [],
        "fotos_procesadas": raw_extraction.get("fotos_procesadas") or meta.get("fotos_procesadas") or [],
        "total_fotos_disponibles": int(
            raw_extraction.get("total_fotos_disponibles") or meta.get("total_fotos_disponibles") or 0
        ),
        "notas_visita_nombre": raw_extraction.get("notas_visita_nombre") or meta.get("notas_visita") or "",
        "notas_visita_texto": raw_extraction.get("notas_visita_texto") or "",
        "inspeccion_tipo": "LOCAL_COMERCIAL" if isinstance(insp, sc.InspeccionLocalComercial) else "VIVIENDA",
        "geo": raw_extraction.get("geo") or None,
        "documental": doc.model_dump(mode="json"),
        "inspeccion": insp.model_dump(mode="json"),
        "tabulado": tab.model_dump(mode="json") if tab is not None else None,
        "redaccion": red.model_dump(mode="json"),
        "adjuntos": adjuntos,
        "usage": usage,
        "evidencias": evidencias,
    }


# ============================================================================
# Catálogos (`tm_arbol.json` por perfil + Enums de `schemas_completo` / `tasa_catalogs`)
# ============================================================================

def _build_tm_profile_tree(tm_raw: dict[str, Any], perfil: str) -> list[dict[str, Any]]:
    is_comercial = perfil.upper() == "LOCAL_COMERCIAL"
    allowed_tipuso = {"", "C"} if is_comercial else {"", "R"}
    target_indices = {"0155", "0201", "0205", "0715", "1255"}
    idx_titles = {
        "0155": "Localidad Tabulada",
        "0201": "Entorno Tabulado",
        "0205": "Infraestructuras y Equipamientos",
        "0715": "Características Constructivas",
        "1255": "Mercado Tabulado",
    }

    tree: list[dict[str, Any]] = []
    for idx in tm_raw.get("indices", []):
        idx_id = str(idx["tmindiceid"]).strip()
        if idx_id not in target_indices:
            continue
        secciones_out: list[dict[str, Any]] = []
        seen_pairs: set[tuple[int, int]] = set()
        for sec in idx.get("secciones", []):
            sec_id = int(sec["tmseccioid"])
            if idx_id == "1255" and sec_id == 4:
                continue
            if idx_id == "0201" and sec_id == 1:
                sec_tu = str(sec.get("tipusoid") or "").strip().upper()
                if is_comercial and sec_tu != "C":
                    continue
                if not is_comercial and sec_tu != "R":
                    continue
            preguntas: list[dict[str, Any]] = []
            for obj in sec.get("objetos", []):
                obj_tu = str(obj.get("tipusoid") or "").strip().upper()
                if obj_tu not in allowed_tipuso:
                    continue
                obj_id = int(obj["tmobjetoid"])
                if (sec_id, obj_id) in seen_pairs:
                    continue
                seen_pairs.add((sec_id, obj_id))
                resps = [
                    {
                        "id": int(r["tmresrapid"]),
                        "corta": str(r.get("descrcorta") or "").strip(),
                        "larga": str(r.get("descrlarga") or r.get("descrcorta") or "").strip(),
                    }
                    for r in obj.get("respuestas", [])
                ]
                preguntas.append(
                    {
                        "tmindiceid": idx_id,
                        "tmseccioid": sec_id,
                        "tmobjetoid": obj_id,
                        "texto": str(obj.get("texto") or "").strip(),
                        "permite_adicion": (idx_id == "0155" and sec_id == 2 and obj_id == 1),
                        "respuestas": resps,
                    }
                )
            if preguntas:
                secciones_out.append(
                    {
                        "tmseccioid": sec_id,
                        "etiqueta": str(sec.get("etiqueta") or f"Sección {sec_id}").strip(),
                        "preguntas": preguntas,
                    }
                )
        tree.append(
            {
                "tmindiceid": idx_id,
                "titulo": idx_titles.get(idx_id, str(idx.get("texto") or idx_id)),
                "secciones": secciones_out,
            }
        )
    return tree


def _enum_options(enum_cls: type[Enum]) -> list[dict[str, str]]:
    out = []
    for m in enum_cls:
        val = str(m.value)
        code = val.split(" - ", 1)[0].strip() if " - " in val else val
        label = val.split(" - ", 1)[1].strip() if " - " in val else val
        out.append({"value": val, "code": code, "label": label})
    return out


def get_catalogs_payload() -> dict[str, Any]:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is not None:
        return _CATALOG_CACHE

    tm_raw = json.loads(TM_ARBOL_JSON.read_text(encoding="utf-8"))
    enum_map: dict[str, type[Enum]] = {
        "RolUnidad": sc.RolUnidad,
        "TipoUnidadDoc": sc.TipoUnidadDoc,
        "DerechoPropiedad": sc.DerechoPropiedad,
        "TipoOcupanteDoc": sc.TipoOcupanteDoc,
        "ContratoArrendamiento": tasa_catalogs.ContratoArrendamiento,
        "CumpleNormativaUrb": sc.CumpleNormativaUrb,
        "SituacionFueraOrdenacion": tasa_catalogs.SituacionFueraOrdenacion,
        "CedulaHabitabilidad": sc.CedulaHabitabilidad,
        "LicenciaOcupacion": sc.LicenciaOcupacion,
        "RegimenProteccionPublica": tasa_catalogs.RegimenProteccionPublica,
        "UsoPrincipalEdificio": sc.UsoPrincipalEdificio,
        "EstadoEdificacionUso": tasa_catalogs.EstadoEdificacionUso,
        "CodigoAdvertenciaAEV": sc.CodigoAdvertenciaAEV,
        "ClaveInstalacion": sc.ClaveInstalacion,
        "ClaveUrbanismo": sc.ClaveUrbanismo,
        "EstadoEdificioActual": sc.EstadoEdificioActual,
        "AntiguedadEdificioTramo": sc.AntiguedadEdificioTramo,
        "CategoriaCalle": sc.CategoriaCalle,
        "TipologiaEdificioMercado": sc.TipologiaEdificioMercado,
        "OrientacionVivienda": sc.OrientacionVivienda,
        "TipoCalefaccionInforme": tasa_catalogs.TipoCalefaccionInforme,
        "AguaCalienteInforme": sc.AguaCalienteInforme,
        "AireAcondicionadoInforme": tasa_catalogs.AireAcondicionadoInforme,
        "ArmariosEmpotrados": sc.ArmariosEmpotrados,
        "NivelHabitabilidad": sc.NivelHabitabilidad,
        "CalidadPiso": sc.CalidadPiso,
        "InteriorExterior": sc.InteriorExterior,
        "CalidadCualitativaMercado": sc.CalidadCualitativaMercado,
        "EstadoAcondicionamientoLocal": sc.EstadoAcondicionamientoLocal,
        "NivelPolivalenciaLocal": sc.NivelPolivalenciaLocal,
        "UbicacionLocal": sc.UbicacionLocal,
        "NivelTresGrados": sc.NivelTresGrados,
        "CalificacionCualitativaActual": sc.CalificacionCualitativaActual,
        "TendenciaCualitativa": sc.TendenciaCualitativa,
        "UbicacionRelativaEntorno": sc.UbicacionRelativaEntorno,
        "EvolucionMercadoIdenti1": sc.EvolucionMercadoIdenti1,
        "DatosAuxEstancias": tasa_catalogs.DatosAuxEstancias,
        "DatosAuxPavimentos": tasa_catalogs.DatosAuxPavimentos,
        "ClasificaDocAdjunto": sc.ClasificaDocAdjunto,
        "ClasificaFotoAdjunta": sc.ClasificaFotoAdjunta,
    }
    img_cat = (
        json.loads(CATALOGOS_IMAGENES_JSON.read_text(encoding="utf-8"))
        if CATALOGOS_IMAGENES_JSON.is_file()
        else {}
    )
    _CATALOG_CACHE = {
        "tm_arbol": {
            "VIVIENDA": _build_tm_profile_tree(tm_raw, "VIVIENDA"),
            "LOCAL_COMERCIAL": _build_tm_profile_tree(tm_raw, "LOCAL_COMERCIAL"),
        },
        "enums": {name: _enum_options(cls) for name, cls in enum_map.items()},
        "clasimagen": img_cat.get("clasificaciones") or [],
        "clasimagen_por_codigo": img_cat.get("clasificaciones_por_codigo") or {},
        "tipos_imagen": img_cat.get("tipos_imagen") or {},
        "reglas_escalado_por_empresa": img_cat.get("reglas_escalado_por_empresa") or {},
    }
    return _CATALOG_CACHE


# ============================================================================
# Hilo de ejecución en segundo plano por Job
# ============================================================================

def _run_job_worker(
    job_id: str,
    job_dir: Path,
    docs_paths: list[Path],
    fotos_paths: list[Path],
    notas_visita: str,
    effort: str,
    nuevo_nnro: str | None,
) -> None:
    stream = _get_or_create_stream(job_id)
    meta_path = job_dir / "job_meta.json"
    tas_path = job_dir / "entrada.tas"
    out_tas = job_dir / "resultado.tas"

    def update_meta(**fields: Any) -> dict[str, Any]:
        meta = _read_json(meta_path) or {"job_id": job_id}
        meta.update(fields)
        meta["updated_at"] = datetime.now().isoformat()
        _write_json(meta_path, meta)
        return meta

    def emit(stage: str, message: str, usage: dict[str, Any] | None = None, finished: bool = False, status: str = "running") -> None:
        ev = {
            "job_id": job_id,
            "stage": stage,
            "status": status,
            "message": message,
            "usage": usage or {},
            "timestamp": datetime.now().isoformat(),
        }
        update_meta(status=status, stage=stage, message=message, usage_live=usage or {})
        stream.push(ev, finished=finished)

    try:
        extraction = extract_expediente(
            tas_path,
            docs_paths,
            fotos_paths,
            notas_visita=notas_visita,
            effort=effort,
            progress_cb=lambda stg, msg, usg: emit(stg, msg, usg, finished=False, status="running"),
            maps_output_dir=job_dir / "mapas",
        )
        _write_json(job_dir / "extraction.json", extraction)
        total_usage = (extraction.get("usage") or {}).get("total") or {}

        emit("patch", "Construyendo y validando `.tas` deterministamente (0 bits NULL, SHA-256 INTOCABLE)...", total_usage)
        build_report = build_tas_from_extraction(
            tas_path, extraction, out_tas, nuevo_nnro=nuevo_nnro, files_base_dir=job_dir
        )
        _write_json(job_dir / "build_report.json", build_report)

        update_meta(
            status="done",
            stage="done",
            message="Tasación generada y verificada correctamente.",
            meta_entrada=build_report["meta_entrada"],
            usage=extraction.get("usage") or {},
            nuevo_nnro=build_report.get("nuevo_nnro"),
            error="",
        )
        emit("done", "Tasación generada y verificada correctamente.", total_usage, finished=True, status="done")
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        update_meta(status="error", stage="error", message=err_msg, error=err_msg)
        stream.push(
            {
                "job_id": job_id,
                "stage": "error",
                "status": "error",
                "message": err_msg,
                "usage": {},
                "timestamp": datetime.now().isoformat(),
            },
            finished=True,
        )


# ============================================================================
# Endpoints REST + SSE
# ============================================================================

@app.get("/")
def serve_index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Falta ./webapp/static/index.html")
    return FileResponse(index_path)


@app.post("/api/inspect-tas")
async def api_inspect_tas(tas_file: UploadFile = File(...)) -> JSONResponse:
    data = await tas_file.read()
    if not data:
        raise HTTPException(status_code=400, detail="El archivo `.tas` subido está vacío.")
    with tempfile.TemporaryDirectory(prefix="web_insp_", dir=str(ROOT / "output")) as td:
        tmp_tas = Path(td) / _safe_filename(tas_file.filename or "entrada.tas", "entrada.tas")
        tmp_tas.write_bytes(data)
        try:
            info = inspect_tas(tmp_tas)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"No se pudo inspeccionar el `.tas`: {exc}") from exc
    return JSONResponse(info)


@app.get("/api/catalogs")
def api_catalogs() -> JSONResponse:
    return JSONResponse(get_catalogs_payload())


@app.post("/api/jobs")
async def api_create_job(
    tas_file: UploadFile = File(...),
    docs: list[UploadFile] = File(default=[]),
    fotos: list[UploadFile] = File(default=[]),
    notas_visita: str = Form(default=""),
    effort: str = Form(default="medium"),
    nuevo_nnro: str = Form(default=""),
) -> JSONResponse:
    if effort not in {"low", "medium", "high", "max"}:
        raise HTTPException(status_code=400, detail=f"Valor `effort` inválido: {effort!r}")

    tas_bytes = await tas_file.read()
    if not tas_bytes:
        raise HTTPException(status_code=400, detail="Falta el archivo `entrada.tas`.")

    job_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    jdir = _job_dir(job_id)
    docs_dir = jdir / "docs"
    fotos_dir = jdir / "fotos"
    docs_dir.mkdir(parents=True, exist_ok=True)
    fotos_dir.mkdir(parents=True, exist_ok=True)

    tas_path = jdir / "entrada.tas"
    tas_path.write_bytes(tas_bytes)

    try:
        meta_entrada = inspect_tas(tas_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Archivo `.tas` no válido: {exc}") from exc

    saved_docs: list[Path] = []
    for up in docs:
        content = await up.read()
        if not content:
            continue
        p = docs_dir / _safe_filename(up.filename or f"doc_{len(saved_docs)+1}.pdf", "doc.pdf")
        p.write_bytes(content)
        saved_docs.append(p)

    saved_fotos: list[Path] = []
    for up in fotos:
        content = await up.read()
        if not content:
            continue
        p = fotos_dir / _safe_filename(up.filename or f"foto_{len(saved_fotos)+1}.jpg", "foto.jpg")
        p.write_bytes(content)
        saved_fotos.append(p)

    if notas_visita.strip():
        (jdir / "notas_visita.txt").write_text(notas_visita, encoding="utf-8")

    nnro_clean = nuevo_nnro.strip() or None
    now_iso = datetime.now().isoformat()
    initial_meta = {
        "job_id": job_id,
        "created_at": now_iso,
        "updated_at": now_iso,
        "status": "running",
        "stage": "inspect",
        "message": "Expediente recibido. Iniciando análisis...",
        "error": "",
        "effort": effort,
        "nuevo_nnro": nnro_clean,
        "tas_filename": tas_file.filename or "entrada.tas",
        "meta_entrada": meta_entrada,
        "docs": [p.name for p in saved_docs],
        "fotos": [p.name for p in saved_fotos],
        "notas_visita": notas_visita,
        "usage": {},
    }
    _write_json(jdir / "job_meta.json", initial_meta)

    stream = _get_or_create_stream(job_id)
    stream.push(
        {
            "job_id": job_id,
            "stage": "inspect",
            "status": "running",
            "message": "Expediente recibido. Iniciando análisis...",
            "usage": {},
            "timestamp": now_iso,
        }
    )

    worker = threading.Thread(
        target=_run_job_worker,
        args=(job_id, jdir, saved_docs, saved_fotos, notas_visita, effort, nnro_clean),
        daemon=True,
    )
    worker.start()

    return JSONResponse({"job_id": job_id, "meta": initial_meta})


@app.get("/api/jobs/{job_id}/events")
async def api_job_events(job_id: str, request: Request) -> StreamingResponse:
    jdir = _job_dir(job_id)
    if not jdir.is_dir():
        raise HTTPException(status_code=404, detail=f"Job no encontrado: {job_id}")

    async def event_generator():
        with _STREAM_LOCK:
            stream = _JOB_STREAMS.get(job_id)

        if stream is None:
            meta = _read_json(jdir / "job_meta.json") or {"status": "done", "stage": "done", "message": "Completado"}
            usage_tot = (meta.get("usage") or {}).get("total") or meta.get("usage_live") or {}
            payload = {
                "job_id": job_id,
                "stage": meta.get("stage") or meta.get("status") or "done",
                "status": meta.get("status") or "done",
                "message": meta.get("message") or "",
                "usage": usage_tot,
                "timestamp": meta.get("updated_at") or datetime.now().isoformat(),
            }
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
            return

        cursor = 0
        while True:
            if await request.is_disconnected():
                break
            batch: list[dict[str, Any]] = []
            done = False
            with stream.cond:
                if cursor < len(stream.events):
                    batch = list(stream.events[cursor:])
                    cursor = len(stream.events)
                done = stream.finished
            for ev in batch:
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
            if done and cursor >= len(stream.events):
                break
            await asyncio.sleep(0.25)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/api/jobs")
def api_list_jobs() -> JSONResponse:
    items: list[dict[str, Any]] = []
    if JOBS_ROOT.is_dir():
        for d in sorted(JOBS_ROOT.iterdir(), key=lambda p: p.name, reverse=True):
            if not d.is_dir():
                continue
            meta = _read_json(d / "job_meta.json")
            if not meta:
                # Reconstruir resumen mínimo si existe entrada.tas
                tas_p = d / "entrada.tas"
                if not tas_p.is_file():
                    continue
                try:
                    mi = inspect_tas(tas_p)
                except Exception:
                    mi = {}
                meta = {
                    "job_id": d.name,
                    "created_at": datetime.fromtimestamp(d.stat().st_mtime).isoformat(),
                    "status": "done" if (d / "resultado.tas").is_file() else "ready",
                    "meta_entrada": mi,
                }
            me = meta.get("meta_entrada") or {}
            enc = me.get("encargo") or {}
            items.append(
                {
                    "job_id": meta.get("job_id") or d.name,
                    "created_at": meta.get("created_at") or "",
                    "updated_at": meta.get("updated_at") or meta.get("created_at") or "",
                    "status": meta.get("status") or "ready",
                    "stage": meta.get("stage") or "",
                    "formato": me.get("formato") or "TNT",
                    "perfil_principal": me.get("perfil_principal") or "VIVIENDA",
                    "nnro": meta.get("nuevo_nnro") or enc.get("NNRO") or "",
                    "localidad": enc.get("LOCAL") or "",
                    "calle": f"{enc.get('TIPOCALLE', '')} {enc.get('CALLE', '')} {enc.get('DATO1', '')}".strip(),
                    "has_resultado": (d / "resultado.tas").is_file(),
                }
            )
    return JSONResponse({"jobs": items})


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> JSONResponse:
    jdir = _job_dir(job_id)
    if not jdir.is_dir():
        raise HTTPException(status_code=404, detail=f"Job no encontrado: {job_id}")

    meta = _read_json(jdir / "job_meta.json") or {"job_id": job_id, "status": "ready"}
    tas_path = jdir / "entrada.tas"
    meta_entrada = meta.get("meta_entrada")
    if not meta_entrada and tas_path.is_file():
        meta_entrada = inspect_tas(tas_path)

    raw_extraction = _read_json(jdir / "extraction.json")
    extraction = (
        _canonical_extraction_payload(raw_extraction, meta_entrada, job_dir=jdir)
        if (raw_extraction and meta_entrada)
        else raw_extraction
    )
    build_report = _read_json(jdir / "build_report.json")
    usage = (extraction or {}).get("usage") or meta.get("usage") or {}

    return JSONResponse(
        {
            "job_id": job_id,
            "meta": meta,
            "meta_entrada": meta_entrada,
            "extraction": extraction,
            "build_report": build_report,
            "usage": usage,
            "docs": _list_dir_names(jdir / "docs"),
            "fotos": _list_dir_names(jdir / "fotos"),
            "mapas": _list_dir_names(jdir / "mapas"),
            "has_resultado": (jdir / "resultado.tas").is_file(),
        }
    )


@app.get("/api/jobs/{job_id}/files/{kind}/{filename}")
def api_get_job_file(job_id: str, kind: str, filename: str) -> FileResponse:
    if kind not in {"fotos", "docs", "mapas"}:
        raise HTTPException(status_code=400, detail="Tipo de archivo inválido (usa 'fotos', 'docs' o 'mapas').")
    jdir = _job_dir(job_id)
    base_dir = (jdir / kind).resolve()
    target = (base_dir / Path(filename).name).resolve()
    if target.parent != base_dir or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Archivo no encontrado: {kind}/{filename}")
    media_type, _ = mimetypes.guess_type(str(target))
    return FileResponse(
        target,
        media_type=media_type or "application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{target.name}"'},
    )


class RebuildRequest(BaseModel):
    extraction: dict[str, Any]
    nuevo_nnro: str | None = None


@app.post("/api/jobs/{job_id}/generate-maps")
def api_generate_job_maps(job_id: str) -> JSONResponse:
    jdir = _job_dir(job_id)
    tas_path = jdir / "entrada.tas"
    if not tas_path.is_file():
        raise HTTPException(status_code=404, detail=f"No existe `entrada.tas` para el job `{job_id}`.")
    raw_extraction = _read_json(jdir / "extraction.json")
    if not raw_extraction:
        raise HTTPException(status_code=404, detail=f"No existe `extraction.json` para el job `{job_id}`.")

    meta_entrada = inspect_tas(tas_path)
    doc, _insp, _tab, _red = normalize_extraction_dict(raw_extraction, meta_entrada)
    geo_info, map_adjuntos = generate_job_geo_and_maps(meta_entrada, doc, jdir / "mapas")
    if geo_info.get("status") != "ok":
        raise HTTPException(
            status_code=422,
            detail=geo_info.get("error") or "No se pudieron obtener coordenadas.",
        )

    canonical_ext = _canonical_extraction_payload(raw_extraction, meta_entrada, job_dir=jdir)
    canonical_ext["documental"]["coordenadas_gps"] = f"{geo_info['lat_str']}, {geo_info['lon_str']}"
    canonical_ext["geo"] = geo_info

    prev_map_incluir = {
        str(a.get("archivo") or "").lower(): bool(a.get("incluir", True))
        for a in (canonical_ext.get("adjuntos") or [])
        if a.get("categoria") == "mapa"
    }
    existing_plsit = int(geo_info.get("existing_plsit_in_entrada") or 0)
    non_map_adj = [a for a in (canonical_ext.get("adjuntos") or []) if a.get("categoria") != "mapa"]
    new_map_adj: list[dict[str, Any]] = []
    for m in map_adjuntos:
        fname_l = str(m.get("archivo") or "").lower()
        inc = prev_map_incluir[fname_l] if fname_l in prev_map_incluir else (existing_plsit == 0)
        new_map_adj.append({**m, "incluir": inc})
    canonical_ext["adjuntos"] = non_map_adj + new_map_adj

    _write_json(jdir / "extraction.json", canonical_ext)

    meta = _read_json(jdir / "job_meta.json") or {"job_id": job_id, "created_at": datetime.now().isoformat()}
    nnro_val = meta.get("nuevo_nnro")
    nnro_clean = nnro_val.strip() if isinstance(nnro_val, str) and nnro_val.strip() else None
    out_tas = jdir / "resultado.tas"
    try:
        build_report = build_tas_from_extraction(
            tas_path, canonical_ext, out_tas, nuevo_nnro=nnro_clean, files_base_dir=jdir
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Error al reconstruir el `.tas` con los mapas: {exc}") from exc
    _write_json(jdir / "build_report.json", build_report)

    meta.update(
        {
            "job_id": job_id,
            "updated_at": datetime.now().isoformat(),
            "status": "done",
            "stage": "done",
            "message": f"Mapas de situación generados ({geo_info['source_label']}).",
            "error": "",
            "meta_entrada": meta_entrada,
        }
    )
    _write_json(jdir / "job_meta.json", meta)

    return JSONResponse(
        {
            "status": "ok",
            "job_id": job_id,
            "extraction": canonical_ext,
            "build_report": build_report,
            "mapas": _list_dir_names(jdir / "mapas"),
            "has_resultado": out_tas.is_file(),
        }
    )


@app.post("/api/jobs/{job_id}/rebuild")
def api_rebuild_job(job_id: str, body: RebuildRequest) -> JSONResponse:
    jdir = _job_dir(job_id)
    tas_path = jdir / "entrada.tas"
    if not tas_path.is_file():
        raise HTTPException(status_code=404, detail=f"No existe `entrada.tas` para el job `{job_id}`.")

    try:
        meta_entrada = inspect_tas(tas_path)
        canonical_ext = _canonical_extraction_payload(body.extraction, meta_entrada, job_dir=jdir)
        _write_json(jdir / "extraction.json", canonical_ext)

        nnro_clean = (body.nuevo_nnro or "").strip() or None
        out_tas = jdir / "resultado.tas"
        build_report = build_tas_from_extraction(
            tas_path, canonical_ext, out_tas, nuevo_nnro=nnro_clean, files_base_dir=jdir
        )
        _write_json(jdir / "build_report.json", build_report)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Error al reconstruir el `.tas`: {exc}") from exc

    meta = _read_json(jdir / "job_meta.json") or {"job_id": job_id, "created_at": datetime.now().isoformat()}
    meta.update(
        {
            "job_id": job_id,
            "updated_at": datetime.now().isoformat(),
            "status": "done",
            "stage": "done",
            "message": "Reconstruido sin llamar a Claude.",
            "error": "",
            "nuevo_nnro": build_report.get("nuevo_nnro"),
            "meta_entrada": meta_entrada,
            "usage": canonical_ext.get("usage") or meta.get("usage") or {},
        }
    )
    _write_json(jdir / "job_meta.json", meta)

    return JSONResponse(
        {
            "status": "ok",
            "job_id": job_id,
            "extraction": canonical_ext,
            "build_report": build_report,
            "has_resultado": out_tas.is_file(),
        }
    )


@app.get("/api/jobs/{job_id}/download")
def api_download_job(job_id: str) -> FileResponse:
    jdir = _job_dir(job_id)
    out_tas = jdir / "resultado.tas"
    if not out_tas.is_file():
        raise HTTPException(status_code=404, detail=f"Aún no existe `resultado.tas` para el job `{job_id}`.")

    meta = _read_json(jdir / "job_meta.json") or {}
    enc = ((meta.get("meta_entrada") or {}).get("encargo")) or {}
    nnro_val = meta.get("nuevo_nnro")
    if isinstance(nnro_val, dict):
        nnro_val = (nnro_val.get("updates") or {}).get("NNRO") or ""
    nnro = str(nnro_val or enc.get("NNRO") or job_id).strip()
    nnro_safe = re.sub(r"[^A-Za-z0-9_\-]", "", nnro) or job_id
    download_name = f"{nnro_safe}_parcheado.tas"
    return FileResponse(
        out_tas,
        media_type="application/zip",
        filename=download_name,
    )


@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str) -> JSONResponse:
    jdir = _job_dir(job_id)
    if jdir.resolve().parent != JOBS_ROOT.resolve():
        raise HTTPException(status_code=400, detail="Ruta de job inválida.")
    if not jdir.is_dir():
        raise HTTPException(status_code=404, detail=f"Job no encontrado: {job_id}")

    with _STREAM_LOCK:
        stream = _JOB_STREAMS.get(job_id)
        if stream is not None and not stream.finished:
            raise HTTPException(
                status_code=409,
                detail="No se puede borrar un expediente mientras está en curso.",
            )

    try:
        shutil.rmtree(jdir)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo borrar el expediente: {exc}") from exc

    with _STREAM_LOCK:
        _JOB_STREAMS.pop(job_id, None)

    return JSONResponse({"status": "ok", "deleted": job_id})


# ============================================================================
# Endpoints del Asistente de Testigos (Extensión Chrome/Edge -> TASA365)
# ============================================================================

class TestigoExtractRequest(BaseModel):
    texto: str
    url: str = ""
    titulo: str = ""
    contexto: str = ""


@app.get("/api/testigos/health")
def api_testigos_health() -> JSONResponse:
    return JSONResponse({"status": "ok", "model": DEFAULT_MODEL})


@app.post("/api/testigos/extract")
def api_testigos_extract(body: TestigoExtractRequest) -> JSONResponse:
    if extract_testigo_from_ad is None:
        raise HTTPException(status_code=501, detail="Módulo de testigos no instalado.")
    try:
        result = extract_testigo_from_ad(
            texto=body.texto,
            url=body.url,
            titulo=body.titulo,
            contexto=body.contexto,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc
    return JSONResponse(result)
