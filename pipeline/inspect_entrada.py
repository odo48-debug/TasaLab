#!/usr/bin/env python3
"""Inspector automático en modo SOLO LECTURA para cualquier archivo `.tas` de entrada.

Detecta automáticamente:
- `formato`: 'TNT' (Tasación Normal Tabulada) o 'TN' (Tasación Normal texto libre).
- `perfil_principal`: 'VIVIENDA', 'LOCAL_COMERCIAL', 'GARAJE', 'TRASTERO' o 'MIXTO'.
- Mapa completo de unidades (`Unid`) y grupos pre-creados (`Usos`, `GDocLeg`, `gDistri`,
  `gTestigo`, `GInstala`, `gTerreno`, `gEdifici`, `gObra`, `gRefCat`, `TeRegis`, `SDISTRI`, `Concepto`).
"""

from __future__ import annotations

import argparse
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from dbfread import DBF


ROOT = Path(__file__).resolve().parent.parent


def classify_unit_tipologia(tipusoid: str, uso: str, nombre_uso: str, nombre_uni: str) -> str:
    """Clasifica una unidad en VIVIENDA, LOCAL_COMERCIAL, GARAJE, TRASTERO u OTRO."""
    tu = tipusoid.strip().upper()
    blob = f"{uso} {nombre_uso} {nombre_uni}".upper()
    if "GARAJ" in blob or "APARC" in blob or "PLAZA" in blob:
        return "GARAJE"
    if "TRAST" in blob or "BODEG" in blob or "ALMAC" in blob:
        if tu == "A" or "TRAST" in blob:
            return "TRASTERO"
    if tu == "C" or "LOCAL" in blob or "COMERC" in blob:
        return "LOCAL_COMERCIAL"
    if tu == "R" or any(w in blob for w in ("PISO", "VIVIEND", "CHALET", "UNIFAM", "ATICO", "ÁTICO", "DUPLEX", "DÚPLEX")):
        return "VIVIENDA"
    if tu == "A":
        return "TRASTERO"
    return "OTRO"


def detect_perfil_principal(
    unidades: list[dict[str, Any]],
    identif: dict[str, Any],
) -> str:
    """Determina el perfil global del expediente: VIVIENDA, LOCAL_COMERCIAL, GARAJE, TRASTERO o MIXTO."""
    principales = [u for u in unidades if int(u.get("VINCULADO") or 0) == 0]
    if not principales:
        principales = unidades

    # Si hay más de un uso principal no anexo (p. ej. VIVIENDA + LOCAL_COMERCIAL) -> MIXTO
    non_annex_types = {
        u["TIPOLOGIA"] for u in principales if u["TIPOLOGIA"] in {"VIVIENDA", "LOCAL_COMERCIAL", "OTRO"}
    }
    if len(non_annex_types) > 1:
        return "MIXTO"
    if len(non_annex_types) == 1:
        only = next(iter(non_annex_types))
        if only in {"VIVIENDA", "LOCAL_COMERCIAL"}:
            return only

    # Si todas son anexos (solo garaje o solo trastero)
    annex_types = {u["TIPOLOGIA"] for u in principales if u["TIPOLOGIA"] in {"GARAJE", "TRASTERO"}}
    if len(annex_types) == 1:
        return next(iter(annex_types))
    if len(annex_types) > 1:
        return "MIXTO"

    # Respaldo por Identif.SIGLASTASA / DESCRINMUE / TITULO
    siglas = str(identif.get("SIGLASTASA") or "").strip().upper()
    desc_blob = f"{identif.get('DESCRINMUE') or ''} {identif.get('TITULO') or ''}".upper()
    if siglas in {"PCT", "PCC"} or "LOCAL" in desc_blob or "COMERC" in desc_blob:
        return "LOCAL_COMERCIAL"
    if "GARAJ" in desc_blob and "PISO" not in desc_blob and "VIVIEND" not in desc_blob:
        return "GARAJE"
    if "TRAST" in desc_blob and "PISO" not in desc_blob and "VIVIEND" not in desc_blob:
        return "TRASTERO"
    return "VIVIENDA"


def inspect_tas(tas_path: Path) -> dict[str, Any]:
    """Inspecciona un archivo `.tas` en modo solo lectura y devuelve su radiografía estructurada."""
    if not tas_path.is_file():
        raise FileNotFoundError(f"No existe el archivo `.tas`: {tas_path.as_posix()}")

    needed_stems = {
        "identif", "unid", "usos", "gdocleg", "gdoclegd", "gdistri", "sdistri",
        "gtestigo", "ginstala", "gterreno", "gedifici", "gobra", "grefcat",
        "fincatas", "teregis", "rteregis", "concepto", "tmrespu", "imagenes",
    }

    with zipfile.ZipFile(tas_path, "r") as zf, tempfile.TemporaryDirectory(
        prefix="insp_tas_", dir=str(ROOT / "output")
    ) as td:
        tmp_dir = Path(td)
        for name in zf.namelist():
            if Path(name).stem.lower() in needed_stems and Path(name).suffix.lower() in {".dbf", ".fpt"}:
                zf.extract(name, tmp_dir)

        def read_rows(stem: str) -> list[dict[str, Any]]:
            for p in tmp_dir.iterdir():
                if p.stem.lower() == stem.lower() and p.suffix.lower() == ".dbf":
                    t = DBF(str(p), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=True)
                    return [dict(r) for r in t]
            return []

        identif = (read_rows("identif") or [{}])[0]
        unid_rows = read_rows("unid")
        usos_rows = read_rows("usos")
        gdocleg_rows = read_rows("gdocleg")
        gdistri_rows = read_rows("gdistri")
        gtestigo_rows = read_rows("gtestigo")
        ginstala_rows = read_rows("ginstala")
        gterreno_rows = read_rows("gterreno")
        gedifici_rows = read_rows("gedifici")
        gobra_rows = read_rows("gobra")
        grefcat_rows = read_rows("grefcat")
        teregis_rows = read_rows("teregis")
        sdistri_rows = read_rows("sdistri")
        concepto_rows = read_rows("concepto")
        tmrespu_rows = read_rows("tmrespu")
        imagenes_rows = read_rows("imagenes")
        existing_plsit_count = sum(
            1 for r in imagenes_rows if str(r.get("CLASIFICA") or "").strip().upper() == "PLSIT"
        )

        usos_by_id = {int(r["USOID"]): r for r in usos_rows}
        gdistri_by_id = {int(r["GDISTRIID"]): str(r.get("DESCRIPCIO") or "").strip() for r in gdistri_rows}
        gtestigo_by_id = {int(r["GTESTIGOID"]): str(r.get("DESCRIPCIO") or "").strip() for r in gtestigo_rows}
        gdocleg_by_id = {int(r["GDOCLEGID"]): str(r.get("DESCRIPCIO") or "").strip() for r in gdocleg_rows}

        unidades: list[dict[str, Any]] = []
        for r in unid_rows:
            uid = int(r.get("UNIDADID") or 0)
            usoid = int(r.get("USOID") or 0)
            u_uso = usos_by_id.get(usoid, {})
            tipuso = str(u_uso.get("TIPUSOID") or "").strip()
            uso_txt = str(u_uso.get("USO") or "").strip()
            nom_uso = str(u_uso.get("NOMBRE") or "").strip()
            nom_uni = str(r.get("NOMBREUNI") or "").strip()
            tipologia = classify_unit_tipologia(tipuso, uso_txt, nom_uso, nom_uni)

            unidades.append(
                {
                    "UNIDADID": uid,
                    "NOMBREUNI": nom_uni,
                    "ORDEN": int(r.get("ORDEN") or 0),
                    "VINCULADO": int(r.get("VINCULADO") or 0),
                    "USOID": usoid,
                    "TIPUSOID": tipuso,
                    "USO": uso_txt,
                    "NOMBRE_USO": nom_uso,
                    "TIPOLOGIA": tipologia,
                    "GDOCLEGID": int(r.get("GDOCLEGID") or 0),
                    "GDOCLEG_DESC": gdocleg_by_id.get(int(r.get("GDOCLEGID") or 0), ""),
                    "GDISTRIID": int(r.get("GDISTRIID") or 0),
                    "GDISTRI_DESC": gdistri_by_id.get(int(r.get("GDISTRIID") or 0), ""),
                    "GTESTIGOID": int(r.get("GTESTIGOID") or 0),
                    "GTESTIGO_DESC": gtestigo_by_id.get(int(r.get("GTESTIGOID") or 0), ""),
                    "GINSTALAID": int(r.get("GINSTALAID") or 0),
                    "GOBRAID": int(r.get("GOBRAID") or 0),
                    "GTERRENOID": int(r.get("GTERRENOID") or 0),
                    "GEDIFICIID": int(r.get("GEDIFICIID") or 0),
                    "GREFCATID": int(r.get("GREFCATID") or 0),
                    "FINCA": str(r.get("FINCA") or "").strip(),
                    "REFCATASTR": str(r.get("REFCATASTR") or "").strip(),
                    "IDUFIR": str(r.get("IDUFIR") or "").strip(),
                }
            )

        tipoficha = str(identif.get("TIPOFICHA") or "").strip().upper()
        formato = "TNT" if tipoficha == "TNT" else "TN"
        perfil = detect_perfil_principal(unidades, identif)

        concepto_por_subca: dict[str, list[str]] = {}
        for r in concepto_rows:
            sub = str(r.get("CLAVESUBCA") or "").strip().upper()
            cla = str(r.get("CLACONCE") or "").strip().upper()
            if sub and cla:
                lst = concepto_por_subca.setdefault(sub, [])
                if cla not in lst:
                    lst.append(cla)

        return {
            "tas_file": tas_path.as_posix(),
            "formato": formato,
            "tipoficha": tipoficha,
            "perfil_principal": perfil,
            "encargo": {
                "IDENTIFID": int(identif.get("IDENTIFID") or 0),
                "EMPRESA": str(identif.get("EMPRESA") or "").strip(),
                "DELEGACIO": str(identif.get("DELEGACIO") or "").strip(),
                "ANRO": str(identif.get("ANRO") or "").strip(),
                "NNRO": str(identif.get("NNRO") or "").strip(),
                "SIGLASTASA": str(identif.get("SIGLASTASA") or "").strip(),
                "TIPOFICHA": tipoficha,
                "PROVINCIID": str(identif.get("PROVINCIID") or "").strip(),
                "MUNICIPID": str(identif.get("MUNICIPID") or "").strip(),
                "LOCAL": str(identif.get("LOCAL") or "").strip(),
                "NUCLEOPOST": str(identif.get("NUCLEOPOST") or "").strip(),
                "CODPOS": str(identif.get("CODPOS") or "").strip(),
                "TIPOCALLE": str(identif.get("TIPOCALLE") or "").strip(),
                "CALLE": str(identif.get("CALLE") or "").strip(),
                "DATO1": str(identif.get("DATO1") or "").strip(),
                "REGPROPID": str(identif.get("REGPROPID") or "").strip(),
                "REGPROP": str(identif.get("REGPROP") or "").strip(),
                "FINALIDAD": str(identif.get("FINALIDAD") or "").strip(),
                "DESCRINMUE": str(identif.get("DESCRINMUE") or "").strip(),
                "TITULO": str(identif.get("TITULO") or "").strip(),
            },
            "unidades_precreadas": unidades,
            "grupos_precreados": {
                "Usos": [{"USOID": int(r["USOID"]), "USO": str(r["USO"]).strip(), "NOMBRE": str(r["NOMBRE"]).strip(), "TIPUSOID": str(r["TIPUSOID"]).strip()} for r in usos_rows],
                "GDocLeg": [{"GDOCLEGID": int(r["GDOCLEGID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in gdocleg_rows],
                "gDistri": [{"GDISTRIID": int(r["GDISTRIID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in gdistri_rows],
                "gTestigo": [{"GTESTIGOID": int(r["GTESTIGOID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip(), "TRIUSO": str(r.get("TRIUSO") or "").strip()} for r in gtestigo_rows],
                "GInstala": [{"GINSTALAID": int(r["GINSTALAID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in ginstala_rows],
                "gTerreno": [{"GTERRENOID": int(r["GTERRENOID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in gterreno_rows],
                "gEdifici": [{"GEDIFICIID": int(r["GEDIFICIID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in gedifici_rows],
                "gObra": [{"GOBRAID": int(r["GOBRAID"]), "DESCRIPCIO": str(r["DESCRIPCIO"]).strip()} for r in gobra_rows],
                "conteos_auxiliares": {
                    "gRefCat": len(grefcat_rows),
                    "TeRegis": len(teregis_rows),
                    "SDISTRI": len(sdistri_rows),
                    "tmRespu": len(tmrespu_rows),
                    "Imagenes": len(imagenes_rows),
                    "existing_plsit_count": existing_plsit_count,
                },
                "Concepto_por_subca": concepto_por_subca,
            },
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspecciona un archivo `.tas` (formato TNT/TN, perfil y árbol de unidades).")
    parser.add_argument("tas_path", type=Path, help="Ruta al archivo `.tas`.")
    args = parser.parse_args()
    info = inspect_tas(args.tas_path.resolve())
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
