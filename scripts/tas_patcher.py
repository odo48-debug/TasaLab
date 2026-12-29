#!/usr/bin/env python3
"""Surgical Visual FoxPro .tas patcher (strictly READ-ONLY on input .tas).

Takes an existing .tas created by the sociedad de tasación, preserves all INTOCABLE
files (históricos, firmas, adjuntos PDF/JPG/ZIP, .sys, .bak, testigos) byte-for-byte,
patches ONLY the target .dbf/.fpt tables specified in a JSON patch (UPDATE and clean
INSERT with automatic local correlative IDs starting from 1, zero SQL NULLs in
`_NullFlags`, and catalog validation against `tasa_catalogs.py`, `tm_arbol.json`,
`registro.json`, `auxadver.json`, `aevadver.json`, and read-only `snap_1/aevadver.dbf`),
optionally updates Identif.NNRO via `--nuevo-nnro`, repacks in flat-root ZIP_DEFLATED,
and runs strict SHA-256 + cell-by-cell dbfread diff + relational key integrity checks.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Any

import dbf
from dbfread import DBF
from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_TAS = ROOT / "exp_entrada" / "240777291401091400631.TAS"
DEFAULT_OUTPUT_TAS = ROOT / "output" / "prueba_parcheado.tas"
CATALOGS_PY = ROOT / "output" / "tasa_catalogs.py"
BIG_CATALOGS_DIR = ROOT / "output" / "catalogos_grandes"
TM_ARBOL_JSON = BIG_CATALOGS_DIR / "tm_arbol.json"
REGISTRO_JSON = BIG_CATALOGS_DIR / "registro.json"
AUXADVER_JSON = BIG_CATALOGS_DIR / "auxadver.json"
AEVADVER_JSON = BIG_CATALOGS_DIR / "aevadver.json"
AEVADVER_IDS_JSON = BIG_CATALOGS_DIR / "aevadver_ids.json"
RESRAPID_JSON = BIG_CATALOGS_DIR / "resrapid.json"
CATALOGOS_IMAGENES_JSON = ROOT / "output" / "catalogos_imagenes.json"
SNAP1_AEVADVER_DBF = ROOT / "snap_1" / "aevadver.dbf"

DEFAULT_IMAGEN_XML = (
    '<?xml version = "1.0" encoding="Windows-1252" standalone="yes"?>\r\n'
    "<VFPData>\r\n"
    "\t<imagenxml>\r\n"
    "\t\t<clasiincai/>\r\n"
    "\t\t<nusecincai>0</nusecincai>\r\n"
    "\t</imagenxml>\r\n"
    "</VFPData>\r\n"
)

# Files/tables that MUST NEVER be modified (preserved byte-for-byte)
# Nota: GTESTIGO e IMAGENES son APPEND_ONLY (prohibido modificar o borrar filas existentes;
# IMAGENES solo admite añadir nuevas filas y conserva intactos los planos PLSIT previos y LTESTIGOI.*).
INTOCABLE_TABLES = {
    "LHISENCAR",
    "LHISFINCA",
    "LNOTIFI",
    "LATASACER",
    "FIRMAS",
    "DTESTIGO",
    "CTESTIGO",
    "LTESTIGO",
    "LTESTIGOD",
    "LTESTIGOI",
    "LTESTIGOP",
    "LTESTIGOR",
    "TMOTOR",
}
APPEND_ONLY_GROUP_TABLES = {"GTESTIGO"}
APPEND_ONLY_TABLES = {"GTESTIGO", "IMAGENES"}

# Metadata for clean INSERT support on empty/child TASA tables
INSERT_TABLE_SPECS: dict[str, dict[str, Any]] = {
    "tmrespu": {
        "pk": "TMRESPUID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {},
        "required": ["IDENTIFID", "TMINDICEID", "TMSECCIOID", "TMOBJETOID"],
    },
    "grefcat": {
        "pk": "GREFCATID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"METODO": 1},
        "required": ["IDENTIFID", "REFCATASTR", "DESCRIPCIO"],
    },
    "fincatas": {
        "pk": "FINCATASID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {},
        "required": ["IDENTIFID", "REFCATAST"],
    },
    "teregis": {
        "pk": "TEREGISID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "REGPROPID": ("Identif.DBF", "REGPROPID"),
        },
        "defaults": {"ORDEN": 99999},
        "required": ["IDENTIFID", "DESTERREG", "REGPROPID"],
    },
    "rteregis": {
        "pk": "RTEREGISID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GTERRENOID": ("gTerreno.DBF", "GTERRENOID"),
        },
        "defaults": {},
        "required": ["IDENTIFID", "GTERRENOID", "TEREGISID"],
    },
    "sdistri": {
        "pk": "SDISTRIID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GDISTRIID": ("gDistri.DBF", "GDISTRIID"),
        },
        "defaults": {"DESCIMANU": 1},
        "required": ["IDENTIFID", "GDISTRIID", "PLANTA"],
    },
    "ddistri": {
        "pk": "DDISTRIID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GDISTRIID": ("gDistri.DBF", "GDISTRIID"),
        },
        "defaults": {"NUMESTANCI": 1},
        "required": ["IDENTIFID", "GDISTRIID", "SDISTRIID", "ESTANCIA"],
    },
    "adverten": {
        "pk": "ADVERTENID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"AUTOMANUAL": "M"},
        "required": ["IDENTIFID", "AUTOMANUAL", "AUXADVERID"],
    },
    "gdoclegd": {
        "pk": "GDOCLEGDID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GDOCLEGID": ("GDocLeg.DBF", "GDOCLEGID"),
        },
        "defaults": {"TIPOPROPI": "PLEDO"},
        "required": ["IDENTIFID", "GDOCLEGID", "PROPIETARI"],
    },
    "gclimati": {
        "pk": "GCLIMATIID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"DESCRIPCIO": "Grupo General"},
        "required": ["IDENTIFID", "DESCRIPCIO"],
    },
    "usos": {
        "pk": "USOID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"ORDEN": 9999},
        "required": ["IDENTIFID", "USO", "NOMBRE", "TIPUSOID"],
    },
    "gdistri": {
        "pk": "GDISTRIID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {},
        "required": ["IDENTIFID", "DESCRIPCIO"],
    },
    "unid": {
        "pk": "UNIDADID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GINSTALAID": ("GInstala.DBF", "GINSTALAID"),
            "GDOCLEGID": ("GDocLeg.DBF", "GDOCLEGID"),
            "GOBRAID": ("gObra.DBF", "GOBRAID"),
            "GTERRENOID": ("gTerreno.DBF", "GTERRENOID"),
            "GEDIFICIID": ("gEdifici.DBF", "GEDIFICIID"),
            "GTESTIGOID": ("gTestigo.DBF", "GTESTIGOID"),
        },
        "defaults": {
            "ORDEN": 1,
            "USOPPALEDI": "R",
            "VIDAUTIL": 100,
            "COEFUNIEDI": 1.0,
            "ESTADOUSO": "T",
            "METCOSTE": 1,
            "METSUPADOC": 1,
            "TIPCALCSEG": "S",
        },
        "required": ["IDENTIFID", "NOMBREUNI", "USOID", "GDISTRIID"],
    },
    "usuperfi": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"CONSTRUTIL": 1.0, "CTF": 1.0},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "uinforme": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"PORCOBREJE": 100.0, "PORCEPROPI": 100.0},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "mercado": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"METK": 1, "COEFHIPOTE": 1.0, "METKH": 5, "COEFKE53": 1.0},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "coste": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {
            "METCOSTER": 1,
            "METREPERSU": 1,
            "METGASNESU": 4,
            "METCOSCON": 1,
            "METGASNECE": 1,
            "PESDEPRECE": 50,
            "PESDEPRECP": 50,
            "VIDAUTILIN": 30,
            "PORCMODVPO": 30.0,
        },
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "costec": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"METGASNESA": 1},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "gdocleg": {
        "pk": "GDOCLEGID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"DESCRIPCIO": "Grupo Legal Finca"},
        "required": ["IDENTIFID", "DESCRIPCIO"],
    },
    "gtestigo": {
        "pk": "GTESTIGOID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {
            "TIPOVALHOM": 1,
            "SUPADOHOM": "U",
            "METSUPADOM": 3,
            "TIPOVALORA": 1,
            "TRIUSO": "XX",
            "ORDEN": 2,
        },
        "required": ["IDENTIFID", "DESCRIPCIO"],
    },
    "rentespe": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"PERIOCOBRO": 12, "PESO": 100.0},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "rentneta": {
        "pk": None,
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"PERIOCOBRO": 12, "PERIOCOBAN": 12, "PESO": 100.0},
        "required": ["IDENTIFID", "UNIDADID"],
    },
    "dcargas": {
        "pk": "DCARGAID",
        "auto_fk": {
            "IDENTIFID": ("Identif.DBF", "IDENTIFID"),
            "GDOCLEGID": ("GDocLeg.DBF", "GDOCLEGID"),
        },
        "defaults": {"TIPOCARGA": "13"},
        "required": ["IDENTIFID", "GDOCLEGID", "OBSERVA"],
    },
    "gcee": {
        "pk": "GCEEID",
        "auto_fk": {"IDENTIFID": ("Identif.DBF", "IDENTIFID")},
        "defaults": {"DESCRIPCIO": "Grupo CEE"},
        "required": ["IDENTIFID", "DESCRIPCIO"],
    },
}


class CatalogContext:
    """Read-only validation catalogs loaded from output/tasa_catalogs.py, catalogos_grandes/, and snap_1/."""

    def __init__(self) -> None:
        self.cat = load_catalogs_module()
        self.tm_arbol = json.loads(TM_ARBOL_JSON.read_text(encoding="utf-8"))
        self.registro: dict[str, str] = json.loads(REGISTRO_JSON.read_text(encoding="utf-8"))
        self.auxadver: dict[str, str] = json.loads(AUXADVER_JSON.read_text(encoding="utf-8"))
        self.auxadver_all_ids: set[int] = {
            int(k.split("|", 1)[1]) for k in self.auxadver if "|" in k and k.split("|", 1)[1].isdigit()
        }
        self.aevadver_json: dict[str, str] = json.loads(AEVADVER_JSON.read_text(encoding="utf-8"))
        self.resrapid: dict[str, dict[str, str]] = json.loads(RESRAPID_JSON.read_text(encoding="utf-8"))

        # Build fast lookup for tm_arbol: (indice, seccion, objeto) -> set of valid tmresrapid ints
        self.tm_valid_triples: dict[tuple[str, int, int], set[int]] = {}
        for idx in self.tm_arbol.get("indices", []):
            idx_id = str(idx["tmindiceid"]).strip()
            for sec in idx.get("secciones", []):
                sec_id = int(sec["tmseccioid"])
                for obj in sec.get("objetos", []):
                    obj_id = int(obj["tmobjetoid"])
                    resps = self.tm_valid_triples.setdefault((idx_id, sec_id, obj_id), set())
                    for resp in obj.get("respuestas", []):
                        resps.add(int(resp["tmresrapid"]))

        # Build AEV advertencias index from aevadver_ids.json (portable), falling back to read-only snap_1/aevadver.dbf
        self.aevadver_by_id: dict[int, dict[str, str]] = {}
        self.aevadver_by_code: dict[str, int] = {}
        if AEVADVER_IDS_JSON.is_file():
            for rec in json.loads(AEVADVER_IDS_JSON.read_text(encoding="utf-8")):
                aid = int(rec["id"])
                code = str(rec["codigo"]).strip()
                cautela = str(rec["cautela"]).strip()
                desc = str(rec["desc"]).strip()
                self.aevadver_by_id[aid] = {
                    "codigo": code,
                    "cautela": cautela,
                    "desc": desc,
                }
                if code and code not in self.aevadver_by_code:
                    self.aevadver_by_code[code] = aid
        elif SNAP1_AEVADVER_DBF.exists():
            t = DBF(str(SNAP1_AEVADVER_DBF), encoding="cp1252", ignore_missing_memofile=True)
            for rec in t:
                aid = int(rec["AEVADVERID"])
                code = str(rec["CODIGOAEV"]).strip()
                cautela = str(rec["CAUTELA"]).strip()
                desc = str(rec["DESCCORTA"]).strip()
                self.aevadver_by_id[aid] = {
                    "codigo": code,
                    "cautela": cautela,
                    "desc": desc,
                }
                if code and code not in self.aevadver_by_code:
                    self.aevadver_by_code[code] = aid

        # Valid CautelaAdvertenciaAEV codes from tasa_catalogs.py
        self.valid_cautelas_aev = {
            str(self.cat.to_tasa_code(m)).strip()
            for m in self.cat.CautelaAdvertenciaAEV
        }

        # Valid REGPROPID set (both "PP|RRRRR" and standalone "RRRRR")
        self.valid_regprop_ids = {k.split("|", 1)[1] for k in self.registro if "|" in k}

        # Catálogo de imágenes (CLASIMAGEN + reglas AUXIMAG.DBF por empresa)
        self.clasimagen: dict[str, str] = {}
        self.auximag_by_empresa: dict[str, dict[str, dict[str, Any]]] = {}
        self.fallback_escalado: dict[str, Any] = {
            "escala": True,
            "max_ancho": 1200,
            "max_largo": 1200,
            "color_bpp": 24,
            "calidad_jpeg": 80,
        }
        if CATALOGOS_IMAGENES_JSON.is_file():
            img_cat = json.loads(CATALOGOS_IMAGENES_JSON.read_text(encoding="utf-8"))
            self.clasimagen = {
                str(k).strip().upper(): str(v).strip()
                for k, v in (img_cat.get("clasificaciones_por_codigo") or {}).items()
            }
            self.auximag_by_empresa = img_cat.get("reglas_escalado_por_empresa") or {}
            fb = img_cat.get("fallback_escalado_foto")
            if isinstance(fb, dict):
                self.fallback_escalado.update(fb)
        elif "CLASIMAGEN" in self.resrapid:
            self.clasimagen = {
                str(k).strip().upper(): str(v).strip()
                for k, v in (self.resrapid.get("CLASIMAGEN") or {}).items()
            }

    def validate_clasimagen(self, clasifica: str, tipo_imagen: int) -> str:
        code = str(clasifica or "").strip().upper()
        if not code:
            if int(tipo_imagen) == 0:
                return ""
            return "FOTOS" if int(tipo_imagen) == 1 else "OTROS"
        if self.clasimagen and code not in self.clasimagen:
            raise ValueError(
                f"Código CLASIFICA={code!r} inválido: no existe en catalogos_imagenes.json (CLASIMAGEN)."
            )
        return code[:5]

    def get_image_scaling_rule(self, empresa: str, clasifica: str) -> dict[str, Any]:
        emp = str(empresa or "00").strip().zfill(2)[:2]
        cls = str(clasifica or "").strip().upper()
        emp_rules = self.auximag_by_empresa.get(emp) or self.auximag_by_empresa.get("00") or {}
        rule = emp_rules.get(cls)
        if rule:
            comp = int(rule.get("compresion", 50))
            quality = max(45, min(95, 100 - comp))
            return {
                "escala": bool(rule.get("escala", True)),
                "max_ancho": int(rule.get("max_ancho") or 1200),
                "max_largo": int(rule.get("max_largo") or 1200),
                "color_bpp": int(rule.get("color_bpp") or 24),
                "calidad_jpeg": quality,
                "source": f"AUXIMAG[{emp}/{cls}]",
            }
        return {
            "escala": True,
            "max_ancho": int(self.fallback_escalado.get("max_ancho", 1200)),
            "max_largo": int(self.fallback_escalado.get("max_largo", 1200)),
            "color_bpp": int(self.fallback_escalado.get("color_bpp", 24)),
            "calidad_jpeg": int(self.fallback_escalado.get("calidad_jpeg", 80)),
            "source": "fallback_1200_q80",
        }

    def validate_tmrespu(self, indice: str, seccion: int, objeto: int, resrapid: int, otra: str = "", adicion: str = "") -> None:
        key = (str(indice).strip(), int(seccion), int(objeto))
        if key not in self.tm_valid_triples:
            raise ValueError(
                f"Código tmRespu inválido contra tm_arbol.json: TMINDICEID={key[0]!r}, "
                f"TMSECCIOID={key[1]}, TMOBJETOID={key[2]} no existe."
            )
        valid_resps = self.tm_valid_triples[key]
        if resrapid == 0:
            if not (otra.strip() or adicion.strip()):
                raise ValueError(
                    f"tmRespu {key} tiene TMRESRAPID=0 sin texto en OTRARESPU/TMADICION."
                )
        elif int(resrapid) not in valid_resps:
            raise ValueError(
                f"TMRESRAPID={resrapid} inválido para tmRespu {key} en tm_arbol.json "
                f"(válidos: {sorted(valid_resps)})."
            )

    def validate_regprop(self, regpropid: str, provinciid: str = "") -> None:
        code = str(regpropid).strip()
        if not code:
            raise ValueError("REGPROPID no puede estar vacío en TeRegis.")
        if provinciid:
            full_key = f"{provinciid.strip()}|{code}"
            if full_key in self.registro:
                return
        if code not in self.valid_regprop_ids:
            raise ValueError(
                f"REGPROPID={code!r} (prov={provinciid!r}) no existe en registro.json."
            )

    def resolve_aevadver_code(self, code: str) -> int:
        c = code.strip()
        if c not in self.aevadver_by_code:
            raise ValueError(f"Código AEV de advertencia no encontrado en aevadver_ids.json / snap_1/aevadver.dbf: {c!r}")
        aid = self.aevadver_by_code[c]
        self.validate_auxadver(aid, empresa="09")
        return aid

    def validate_auxadver(self, auxadverid: int, empresa: str = "09") -> None:
        aid = int(auxadverid)
        if aid <= 0:
            raise ValueError(f"AUXADVERID debe ser > 0, recibido {aid}.")
        if aid >= 10000:
            info = self.aevadver_by_id.get(aid)
            if not info:
                raise ValueError(f"AUXADVERID AEV={aid} no existe en aevadver_ids.json / snap_1/aevadver.dbf.")
            if info["codigo"] not in self.aevadver_json:
                raise ValueError(
                    f"AUXADVERID AEV={aid} (código {info['codigo']!r}) no encontrado en aevadver.json."
                )
            if info["cautela"] and info["cautela"] not in self.valid_cautelas_aev:
                raise ValueError(
                    f"Cautela AEV {info['cautela']!r} de AUXADVERID={aid} no está en tasa_catalogs.CautelaAdvertenciaAEV."
                )
        else:
            emp = empresa.strip()
            if f"{emp}|{aid}" not in self.auxadver and f"00|{aid}" not in self.auxadver and aid not in self.auxadver_all_ids:
                raise ValueError(
                    f"AUXADVERID={aid} no existe en auxadver.json para empresa {emp!r} ni en el catálogo auxiliar."
                )


def load_catalogs_module() -> Any:
    spec = importlib.util.spec_from_file_location("tasa_catalogs", CATALOGS_PY)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tasa_catalogs"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_default_3cell_patch() -> dict[str, Any]:
    """Minimal controlled 3-cell technical test patch."""
    return {
        "description": "Prueba controlada mínima de 3 celdas (Memo Observ, superficie uSuperfi y catálogo uInforme)",
        "operations": [
            {
                "table": "Observ.DBF",
                "action": "update",
                "row_index": 0,
                "set": {
                    "JUICRITICO": "PRUEBA_PATCH_OK — Texto cp1252 verificado: áéíóúñ ÁÉÍÓÚÑ 1º 2ª.",
                },
            },
            {
                "table": "uSuperfi.DBF",
                "action": "update",
                "where": {"UNIDADID": 1},
                "set": {
                    "UTIL": 95.5,
                },
            },
            {
                "table": "uInforme.DBF",
                "action": "update",
                "where": {"UNIDADID": 1},
                "set": {
                    "TIPOCALEF": {
                        "enum": "TipoCalefaccionInforme",
                        "value": "IND - Individual",
                    }
                },
            },
        ],
    }


def build_insert_validation_patch() -> dict[str, Any]:
    """Coherent minimal INSERT test across all 8 empty target blocks."""
    return {
        "description": (
            "Validación de INSERT limpios en tmRespu, gRefCat, FinCatas, TeRegis, "
            "RTeRegis, SDISTRI, dDistri y Adverten (con enlace de claves y 0 bits NULL)"
        ),
        "operations": [
            # 1) 3 respuestas válidas en tmRespu (tipo de núcleo, mercado y característica constructiva)
            {
                "table": "tmRespu.DBF",
                "action": "insert",
                "set": {
                    "TMINDICEID": "0155",  # Localidad Tabulada
                    "TMSECCIOID": 1,       # TIPO DE NÚCLEO
                    "TMOBJETOID": 1,       # TIPO DE NÚCLEO
                    "TMRESRAPID": 4,       # CABECERA COMARCAL
                },
            },
            {
                "table": "tmRespu.DBF",
                "action": "insert",
                "set": {
                    "TMINDICEID": "1255",  # Mercado Tabulado
                    "TMSECCIOID": 1,       # OFERTA
                    "TMOBJETOID": 1,       # TIPO DE OFERTA EXISTENTE
                    "TMRESRAPID": 2,       # MERCADO SECUNDARIO
                },
            },
            {
                "table": "tmRespu.DBF",
                "action": "insert",
                "set": {
                    "TMINDICEID": "0715",  # Caracter.construc. Tabuladas
                    "TMSECCIOID": 1,       # ELEMENTOS FUNDAMENTALES DE LA EDIFICACIÓN
                    "TMOBJETOID": 2,       # ESTRUCTURA
                    "TMRESRAPID": 3,       # Hormigon Armado
                },
            },
            # 2) 1 referencia catastral ficticia en gRefCat (+ enlace en Unid) y FinCatas
            {
                "table": "gRefCat.DBF",
                "action": "insert",
                "save_as": "grefcat_1",
                "set": {
                    "REFCATASTR": "9999904PG3404N",
                    "METODO": 1,
                    "LATITUD": "41.9408000000000",
                    "LONGITUD": "-7.4363000000000",
                    "DESCRIPCIO": "RefCat9999904PG3404N",
                    "RIESVOLCAN": "0",
                    "DOMPUBMATE": "0",
                    "ALTATENSIO": "0",
                    "OLEODGASEO": "0",
                },
            },
            {
                "table": "Unid.DBF",
                "action": "update",
                "where": {"UNIDADID": 1},
                "set": {
                    "GREFCATID": {"ref": "grefcat_1"},
                },
            },
            {
                "table": "FinCatas.DBF",
                "action": "insert",
                "set": {
                    "UNIDADID": 1,
                    "TEREGISID": 0,
                    "REFCATAST": "9999904PG3404N0001AB",
                    "OBSERVACIO": "Referencia catastral ficticia de prueba (cp1252: 1º).",
                },
            },
            # 3) 1 registro de prueba en TeRegis / RTeRegis
            {
                "table": "TeRegis.DBF",
                "action": "insert",
                "save_as": "teregis_1",
                "set": {
                    "DESTERREG": "Finca 1",
                    "REGPROPID": "00085",  # 32|00085 VERIN-VIANA DO BOLO
                    "FINCA": "0000019610",
                    "LIBRO": "0123",
                    "TOMO": "0672",
                    "FOLIO": "0162",
                    "INSCRIPCIO": "1",
                    "REFCATAST": "9999904PG3404N0001AB",
                    "ORDEN": 99999,
                    "OBSERVACIO": "Finca registral de prueba enlazada al grupo de terreno.",
                },
            },
            {
                "table": "RTeRegis.DBF",
                "action": "insert",
                "set": {
                    "GTERRENOID": 1,
                    "TEREGISID": {"ref": "teregis_1"},
                },
            },
            # 4) 1 planta en SDISTRI con 2 estancias en dDistri (Salón y Dormitorios)
            {
                "table": "SDISTRI.DBF",
                "action": "insert",
                "save_as": "sdistri_1",
                "set": {
                    "GDISTRIID": 1,
                    "PLANTA": "Planta Primera",
                    "DESCRIPLAN": "Salón y dormitorio de prueba en planta primera.",
                    "DESCIMANU": 1,
                },
            },
            {
                "table": "dDistri.DBF",
                "action": "insert",
                "set": {
                    "GDISTRIID": 1,
                    "SDISTRIID": {"ref": "sdistri_1"},
                    "ESTANCIA": {
                        "enum": "DatosAuxEstancias",
                        "value": "01 - Salón",
                        "extract": "label",
                    },
                    "PAVIMENTOS": {
                        "enum": "DatosAuxPavimentos",
                        "value": "03 - Tarima",
                        "extract": "label",
                    },
                    "PAREDES": "Pintura",
                    "TECHOS": "Pintura",
                    "SUPERESTAN": 22.5,
                    "NUMESTANCI": 1,
                },
            },
            {
                "table": "dDistri.DBF",
                "action": "insert",
                "set": {
                    "GDISTRIID": 1,
                    "SDISTRIID": {"ref": "sdistri_1"},
                    "ESTANCIA": {
                        "enum": "DatosAuxEstancias",
                        "value": "03 - Dormitorios",
                        "extract": "label",
                    },
                    "PAVIMENTOS": {
                        "enum": "DatosAuxPavimentos",
                        "value": "03 - Tarima",
                        "extract": "label",
                    },
                    "PAREDES": "Pintura",
                    "TECHOS": "Pintura",
                    "SUPERESTAN": 14.0,
                    "NUMESTANCI": 1,
                },
            },
            # 5) 1 advertencia de prueba en Adverten (código AEV [ODC9][A1] -> 10061)
            {
                "table": "Adverten.DBF",
                "action": "insert",
                "set": {
                    "AUTOMANUAL": "M",
                    "AUXADVERID": {"aevadver": "[ODC9][A1]"},
                    "DESCAMPLI": "Advertencia de prueba: no se ha aportado certificado de eficiencia energética.",
                },
            },
        ],
    }


def resolve_patch_value(raw_val: Any, ctx: CatalogContext, refs: dict[str, Any]) -> Any:
    """Resolve {'enum': ...}, {'ref': ...}, or {'aevadver': ...} expressions."""
    if isinstance(raw_val, dict):
        if "ref" in raw_val:
            ref_name = raw_val["ref"]
            if ref_name not in refs:
                raise KeyError(f"Referencia `{ref_name}` no definida por un paso previo (`save_as`).")
            return refs[ref_name]
        if "aevadver" in raw_val:
            return ctx.resolve_aevadver_code(raw_val["aevadver"])
        if "enum" in raw_val and "value" in raw_val:
            enum_cls = getattr(ctx.cat, raw_val["enum"])
            member = enum_cls(raw_val["value"])
            extract = raw_val.get("extract", "code")
            if extract == "label":
                val_str = str(member.value)
                return val_str.split(" - ", 1)[1] if " - " in val_str else val_str
            return ctx.cat.to_tasa_code(member)
    return raw_val


def find_table_file(work_dir: Path, table_name: str) -> Path:
    target = table_name.lower()
    if not target.endswith(".dbf"):
        target += ".dbf"
    for p in work_dir.iterdir():
        if p.is_file() and p.name.lower() == target:
            return p
    raise FileNotFoundError(f"Tabla no encontrada en el .tas: {table_name}")


def read_dbf_rows(work_dir: Path, table_name: str) -> list[dict[str, Any]]:
    p = find_table_file(work_dir, table_name)
    t = DBF(str(p), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=True)
    return [dict(r) for r in t]


def get_first_field_value(work_dir: Path, table_name: str, col_name: str) -> Any:
    rows = read_dbf_rows(work_dir, table_name)
    if not rows:
        raise LookupError(f"Tabla padre `{table_name}` vacía; no se puede resolver `{col_name}`.")
    for k, v in rows[0].items():
        if k.lower() == col_name.lower():
            return v.strip() if isinstance(v, str) else v
    raise KeyError(f"Columna `{col_name}` no encontrada en tabla padre `{table_name}`.")


def get_existing_col_values(work_dir: Path, table_name: str, col_name: str) -> set[Any]:
    rows = read_dbf_rows(work_dir, table_name)
    out: set[Any] = set()
    for r in rows:
        for k, v in r.items():
            if k.lower() == col_name.lower():
                out.add(v.strip() if isinstance(v, str) else v)
                break
    return out


def parse_dbf_field_specs(tbl: dbf.Table) -> dict[str, tuple[str, str, int, int]]:
    fmap: dict[str, tuple[str, str, int, int]] = {}
    for spec in tbl.structure():
        parts = spec.split()
        fname = parts[0]
        ftype_raw = parts[1]
        ftype = ftype_raw[0].upper()
        flen, fdec = 0, 0
        if "(" in ftype_raw:
            inside = ftype_raw.split("(")[1].split(")")[0]
            nums = inside.split(",")
            flen = int(nums[0])
            fdec = int(nums[1]) if len(nums) > 1 else 0
        fmap[fname.lower()] = (fname, ftype, flen, fdec)
    return fmap


def coerce_value(val: Any, ftype: str, flen: int, fdec: int) -> Any:
    if val is None:
        raise ValueError("No se permite escribir None/NULL en tablas Visual FoxPro de TASA.")
    if ftype == "C":
        s = str(val)
        if flen > 0 and len(s) > flen:
            s = s[:flen]
        return s
    if ftype == "M":
        return str(val)
    if ftype == "I":
        return int(val)
    if ftype in ("N", "F", "B"):
        return float(val) if fdec > 0 else int(round(float(val)))
    if ftype == "D":
        return val if isinstance(val, date) and not isinstance(val, datetime) else date.fromisoformat(str(val)[:10])
    if ftype == "T":
        return val if isinstance(val, datetime) else datetime.fromisoformat(str(val))
    if ftype == "L":
        return bool(val)
    return val


def clear_nullflags_in_dbf(table_path: Path) -> None:
    """Zero out all `_NullFlags` bytes across records so Visual FoxPro never sees SQL NULLs."""
    t_meta = DBF(str(table_path), encoding="cp1252", ignore_missing_memofile=True, load=False)
    if t_meta.header.numrecords == 0:
        return
    nf_offset = 1
    nf_len = 0
    for f in t_meta.fields:
        if f.name.lower() == "_nullflags":
            nf_len = f.length
            break
        nf_offset += f.length
    if nf_len == 0:
        return

    raw = bytearray(table_path.read_bytes())
    hdr_len = t_meta.header.headerlen
    rec_len = t_meta.header.recordlen
    zeros = b"\x00" * nf_len
    for i in range(t_meta.header.numrecords):
        rec_start = hdr_len + i * rec_len
        raw[rec_start + nf_offset : rec_start + nf_offset + nf_len] = zeros
    table_path.write_bytes(bytes(raw))


def validate_insert_row(
    work_dir: Path,
    stem_lower: str,
    row_values: dict[str, Any],
    ctx: CatalogContext,
) -> None:
    """Validate mandatory columns, foreign keys, and catalog codes before inserting a row."""
    spec = INSERT_TABLE_SPECS.get(stem_lower)
    if not spec:
        return

    upper_vals = {k.upper(): v for k, v in row_values.items()}
    for req_col in spec["required"]:
        v = upper_vals.get(req_col)
        if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, int) and req_col.endswith("ID") and v <= 0):
            raise ValueError(f"Columna obligatoria `{req_col}` vacía o inválida al insertar en `{stem_lower}`.")

    # IDENTIFID must match Identif.DBF
    identif_id = int(get_first_field_value(work_dir, "Identif.DBF", "IDENTIFID"))
    if int(upper_vals.get("IDENTIFID", 0)) != identif_id:
        raise ValueError(
            f"IDENTIFID={upper_vals.get('IDENTIFID')} en `{stem_lower}` no coincide con Identif.IDENTIFID={identif_id}."
        )

    if stem_lower == "tmrespu":
        ctx.validate_tmrespu(
            indice=str(upper_vals.get("TMINDICEID", "")),
            seccion=int(upper_vals.get("TMSECCIOID", 0)),
            objeto=int(upper_vals.get("TMOBJETOID", 0)),
            resrapid=int(upper_vals.get("TMRESRAPID", 0)),
            otra=str(upper_vals.get("OTRARESPU", "")),
            adicion=str(upper_vals.get("TMADICION", "")),
        )

    elif stem_lower == "grefcat":
        refc = str(upper_vals.get("REFCATASTR", "")).strip()
        if not (14 <= len(refc) <= 20) or not refc.isalnum():
            raise ValueError(f"gRefCat.REFCATASTR inválida: {refc!r} (esperado 14..20 alfanumérico).")

    elif stem_lower == "fincatas":
        refc = str(upper_vals.get("REFCATAST", "")).strip()
        if not (14 <= len(refc) <= 20) or not refc.isalnum():
            raise ValueError(f"FinCatas.REFCATAST inválida: {refc!r} (esperado 14..20 alfanumérico).")
        uid = int(upper_vals.get("UNIDADID", 0))
        tid = int(upper_vals.get("TEREGISID", 0))
        if uid <= 0 and tid <= 0:
            raise ValueError("FinCatas requiere UNIDADID > 0 o TEREGISID > 0.")
        if uid > 0 and uid not in get_existing_col_values(work_dir, "Unid.DBF", "UNIDADID"):
            raise ValueError(f"FinCatas.UNIDADID={uid} no existe en Unid.DBF.")
        if tid > 0 and tid not in get_existing_col_values(work_dir, "TeRegis.DBF", "TEREGISID"):
            raise ValueError(f"FinCatas.TEREGISID={tid} no existe en TeRegis.DBF.")

    elif stem_lower == "teregis":
        prov = str(get_first_field_value(work_dir, "Identif.DBF", "PROVINCIID"))
        ctx.validate_regprop(str(upper_vals.get("REGPROPID", "")), provinciid=prov)
        gid = int(upper_vals.get("GREFCATID", 0))
        if gid > 0 and gid not in get_existing_col_values(work_dir, "gRefCat.DBF", "GREFCATID"):
            raise ValueError(f"TeRegis.GREFCATID={gid} no existe en gRefCat.DBF.")

    elif stem_lower == "rteregis":
        gtid = int(upper_vals.get("GTERRENOID", 0))
        tid = int(upper_vals.get("TEREGISID", 0))
        if gtid not in get_existing_col_values(work_dir, "gTerreno.DBF", "GTERRENOID"):
            raise ValueError(f"RTeRegis.GTERRENOID={gtid} no existe en gTerreno.DBF.")
        if tid not in get_existing_col_values(work_dir, "TeRegis.DBF", "TEREGISID"):
            raise ValueError(f"RTeRegis.TEREGISID={tid} no existe en TeRegis.DBF.")

    elif stem_lower == "sdistri":
        gdid = int(upper_vals.get("GDISTRIID", 0))
        if gdid not in get_existing_col_values(work_dir, "gDistri.DBF", "GDISTRIID"):
            raise ValueError(f"SDISTRI.GDISTRIID={gdid} no existe en gDistri.DBF.")

    elif stem_lower == "ddistri":
        gdid = int(upper_vals.get("GDISTRIID", 0))
        sdid = int(upper_vals.get("SDISTRIID", 0))
        if gdid not in get_existing_col_values(work_dir, "gDistri.DBF", "GDISTRIID"):
            raise ValueError(f"dDistri.GDISTRIID={gdid} no existe en gDistri.DBF.")
        sd_pairs = {
            (int(r["GDISTRIID"]), int(r["SDISTRIID"]))
            for r in read_dbf_rows(work_dir, "SDISTRI.DBF")
        }
        if (gdid, sdid) not in sd_pairs:
            raise ValueError(
                f"dDistri (GDISTRIID={gdid}, SDISTRIID={sdid}) no existe en SDISTRI.DBF."
            )
        tiest = str(upper_vals.get("TIESTANCIA", "")).strip()
        if tiest:
            valid_est365 = ctx.resrapid.get("ESTANCI365", {})
            valid_aux = {str(ctx.cat.to_tasa_code(m)).strip() for m in ctx.cat.DatosAuxEstancias}
            if tiest not in valid_est365 and tiest not in valid_aux:
                raise ValueError(
                    f"dDistri.TIESTANCIA={tiest!r} no existe en ESTANCI365 ni en DatosAuxEstancias."
                )

    elif stem_lower == "adverten":
        am = str(upper_vals.get("AUTOMANUAL", "")).strip().upper()
        if am not in {"M", "A"}:
            raise ValueError(f"Adverten.AUTOMANUAL={am!r} inválido (debe ser 'M' o 'A').")
        emp = str(get_first_field_value(work_dir, "Identif.DBF", "EMPRESA"))
        ctx.validate_auxadver(int(upper_vals.get("AUXADVERID", 0)), empresa=emp)

    elif stem_lower == "gdoclegd":
        gdl = int(upper_vals.get("GDOCLEGID", 0))
        if gdl not in get_existing_col_values(work_dir, "GDocLeg.DBF", "GDOCLEGID"):
            raise ValueError(f"gDocLegD.GDOCLEGID={gdl} no existe en GDocLeg.DBF.")
        tp = str(upper_vals.get("TIPOPROPI", "")).strip()
        valid_tp = set(ctx.resrapid.get("TIPOPROPIT", {}).keys())
        if tp and valid_tp and tp not in valid_tp:
            raise ValueError(f"gDocLegD.TIPOPROPI={tp!r} inválido (válidos: {sorted(valid_tp)}).")

    elif stem_lower == "unid":
        usoid = int(upper_vals.get("USOID", 0))
        gdid = int(upper_vals.get("GDISTRIID", 0))
        vinc = int(upper_vals.get("VINCULADO", 0))
        if usoid not in get_existing_col_values(work_dir, "Usos.DBF", "USOID"):
            raise ValueError(f"Unid.USOID={usoid} no existe en Usos.DBF.")
        if gdid not in get_existing_col_values(work_dir, "gDistri.DBF", "GDISTRIID"):
            raise ValueError(f"Unid.GDISTRIID={gdid} no existe en gDistri.DBF.")
        if vinc > 0 and vinc not in get_existing_col_values(work_dir, "Unid.DBF", "UNIDADID"):
            raise ValueError(f"Unid.VINCULADO={vinc} no existe en Unid.DBF.")

    elif stem_lower in {"usuperfi", "uinforme", "mercado", "coste", "costec", "rentespe", "rentneta"}:
        uid = int(upper_vals.get("UNIDADID", 0))
        if uid not in get_existing_col_values(work_dir, "Unid.DBF", "UNIDADID"):
            raise ValueError(f"{stem_lower}.UNIDADID={uid} no existe en Unid.DBF.")

    elif stem_lower == "dcargas":
        gdl = int(upper_vals.get("GDOCLEGID", 0))
        if gdl not in get_existing_col_values(work_dir, "GDocLeg.DBF", "GDOCLEGID"):
            raise ValueError(f"dCargas.GDOCLEGID={gdl} no existe en GDocLeg.DBF.")


def apply_operation(
    work_dir: Path,
    op: dict[str, Any],
    ctx: CatalogContext,
    refs: dict[str, Any],
) -> tuple[str, int, int | None]:
    table_path = find_table_file(work_dir, op["table"])
    stem_upper = table_path.stem.upper()
    stem_lower = table_path.stem.lower()
    if stem_upper in INTOCABLE_TABLES:
        raise ValueError(f"OPERACIÓN BLOQUEADA: la tabla `{table_path.name}` es INTOCABLE y no puede parchearse.")

    action = op.get("action", "update").lower()
    if stem_upper in APPEND_ONLY_TABLES and action == "update":
        raise ValueError(
            f"OPERACIÓN BLOQUEADA: `{table_path.name}` es APPEND_ONLY (no se permite `update` sobre filas existentes)."
        )
    raw_set: dict[str, Any] = dict(op.get("set", {}))
    if not raw_set:
        raise ValueError(f"Operación vacía sin campos en `set` para {table_path.name}")

    spec = INSERT_TABLE_SPECS.get(stem_lower)
    inserted_pk: int | None = None

    # Pre-fill auto FKs & defaults on INSERT (for UPSERT, defer defaults until we know no row matched)
    if action == "insert" and spec:
        existing_keys_lower = {k.lower() for k in raw_set}
        for fk_col, (parent_tbl, parent_col) in spec["auto_fk"].items():
            if fk_col.lower() not in existing_keys_lower:
                raw_set[fk_col] = get_first_field_value(work_dir, parent_tbl, parent_col)
                existing_keys_lower.add(fk_col.lower())
        # Special case for FinCatas: auto-fill UNIDADID if neither UNIDADID nor TEREGISID provided
        if stem_lower == "fincatas" and "unidadid" not in existing_keys_lower and "teregisid" not in existing_keys_lower:
            raw_set["UNIDADID"] = get_first_field_value(work_dir, "Unid.DBF", "UNIDADID")
            existing_keys_lower.add("unidadid")
        for def_col, def_val in spec["defaults"].items():
            if def_col.lower() not in existing_keys_lower:
                raw_set[def_col] = def_val
                existing_keys_lower.add(def_col.lower())
    elif action == "upsert" and spec:
        upsert_by_lower_pre = {k.lower() for k in op.get("upsert_by", [])}
        existing_keys_lower = {k.lower() for k in raw_set}
        for fk_col, (parent_tbl, parent_col) in spec["auto_fk"].items():
            if fk_col.lower() in upsert_by_lower_pre and fk_col.lower() not in existing_keys_lower:
                raw_set[fk_col] = get_first_field_value(work_dir, parent_tbl, parent_col)
                existing_keys_lower.add(fk_col.lower())

    tbl = dbf.Table(str(table_path), codepage="cp1252")
    tbl.open(mode=dbf.READ_WRITE)
    affected = 0
    try:
        fmap = parse_dbf_field_specs(tbl)

        # If action == "upsert", check if an existing row matches `upsert_by` keys
        upsert_matched_rec = None
        if action == "upsert":
            upsert_by: list[str] = op.get("upsert_by", [])
            if not upsert_by:
                raise ValueError(f"Acción `upsert` en {table_path.name} requiere `upsert_by`.")
            key_targets: dict[str, Any] = {}
            for uk in upsert_by:
                uk_l = uk.lower()
                actual_uk, ftype, flen, fdec = fmap[uk_l]
                raw_uk_val = None
                for rk, rv in raw_set.items():
                    if rk.lower() == uk_l:
                        raw_uk_val = rv
                        break
                if raw_uk_val is None:
                    raise KeyError(f"Columna `upsert_by` `{uk}` no presente en `set` para {table_path.name}.")
                res_v = coerce_value(resolve_patch_value(raw_uk_val, ctx, refs), ftype, flen, fdec)
                key_targets[actual_uk] = res_v.strip() if isinstance(res_v, str) else res_v

            for rec in tbl:
                if dbf.is_deleted(rec):
                    continue
                ok = True
                for ak, expected in key_targets.items():
                    cur = rec[ak]
                    if isinstance(cur, str):
                        cur = cur.strip()
                    if cur != expected:
                        ok = False
                        break
                if ok:
                    upsert_matched_rec = rec
                    if spec and spec.get("pk"):
                        pk_actual = fmap[spec["pk"].lower()][0]
                        inserted_pk = int(rec[pk_actual])
                    break

        # Auto-calculate correlative local PK starting from 1 on INSERT (or unmatched UPSERT)
        is_insert_mode = action == "insert" or (action == "upsert" and upsert_matched_rec is None)
        if action == "upsert" and upsert_matched_rec is None and spec:
            existing_keys_lower = {k.lower() for k in raw_set}
            for fk_col, (parent_tbl, parent_col) in spec["auto_fk"].items():
                if fk_col.lower() not in existing_keys_lower:
                    raw_set[fk_col] = get_first_field_value(work_dir, parent_tbl, parent_col)
                    existing_keys_lower.add(fk_col.lower())
            if stem_lower == "fincatas" and "unidadid" not in existing_keys_lower and "teregisid" not in existing_keys_lower:
                raw_set["UNIDADID"] = get_first_field_value(work_dir, "Unid.DBF", "UNIDADID")
                existing_keys_lower.add("unidadid")
            for def_col, def_val in spec["defaults"].items():
                if def_col.lower() not in existing_keys_lower:
                    raw_set[def_col] = def_val
                    existing_keys_lower.add(def_col.lower())
        if is_insert_mode and spec and spec.get("pk"):
            pk_col = spec["pk"]
            pk_actual = fmap[pk_col.lower()][0]
            explicit_pk = None
            for k in list(raw_set.keys()):
                if k.lower() == pk_col.lower():
                    explicit_pk = raw_set[k]
                    break
            if explicit_pk is None or explicit_pk == "$auto":
                max_id = 0
                for rec in tbl:
                    if dbf.is_deleted(rec):
                        continue
                    cur_id = int(rec[pk_actual])
                    if cur_id > max_id:
                        max_id = cur_id
                next_id = max_id + 1
                raw_set[pk_actual] = next_id
                inserted_pk = next_id
            else:
                inserted_pk = int(resolve_patch_value(explicit_pk, ctx, refs))

        coerced_updates: dict[str, Any] = {}
        for col, raw_v in raw_set.items():
            kl = col.lower()
            if kl not in fmap:
                raise KeyError(f"Columna `{col}` no existe en `{table_path.name}`")
            actual_name, ftype, flen, fdec = fmap[kl]
            resolved = resolve_patch_value(raw_v, ctx, refs)
            coerced_updates[actual_name] = coerce_value(resolved, ftype, flen, fdec)

        if action == "update":
            where: dict[str, Any] | None = op.get("where")
            row_index: int | None = op.get("row_index")
            for idx, rec in enumerate(tbl):
                if dbf.is_deleted(rec):
                    continue
                matched = False
                if where is not None:
                    matched = True
                    for wk, wv in where.items():
                        actual_w = fmap[wk.lower()][0]
                        cur = rec[actual_w]
                        if isinstance(cur, str):
                            cur = cur.strip()
                        if cur != wv:
                            matched = False
                            break
                elif row_index is not None:
                    matched = idx == row_index
                else:
                    matched = idx == 0

                if matched:
                    dbf.write(rec, **coerced_updates)
                    affected += 1
                    if row_index is not None:
                        break
            if affected == 0 and not op.get("ignore_missing_row", False):
                raise LookupError(f"Ninguna fila coincidió para UPDATE en {table_path.name} (where={where}, row_index={row_index})")

        elif action == "upsert" and upsert_matched_rec is not None:
            # En tablas append-only (gTestigo), si ya existe el grupo, reutilizamos su PK sin modificar la fila existente
            if stem_upper in APPEND_ONLY_GROUP_TABLES:
                affected = 0
            else:
                # Remove PK from update payload if auto/existing
                upd_fields = dict(coerced_updates)
                if spec and spec.get("pk"):
                    pk_actual = fmap[spec["pk"].lower()][0]
                    upd_fields.pop(pk_actual, None)
                upsert_by_actual_lower = {k.lower() for k in op.get("upsert_by", [])}
                if not upd_fields or all(k.lower() in upsert_by_actual_lower for k in upd_fields):
                    affected = 0
                else:
                    if spec:
                        merged = {k: upsert_matched_rec[k] for k in [x[0] for x in fmap.values()]}
                        merged.update(upd_fields)
                        validate_insert_row(work_dir, stem_lower, merged, ctx)
                    dbf.write(upsert_matched_rec, **upd_fields)
                    affected = 1

        elif is_insert_mode:
            # Build complete non-NULL FoxPro defaults, then overlay coerced_updates
            new_row: dict[str, Any] = {}
            for actual_name, ftype, _, fdec in fmap.values():
                if ftype == "I":
                    new_row[actual_name] = 0
                elif ftype in ("N", "F", "B"):
                    new_row[actual_name] = 0.0 if fdec > 0 else 0
                elif ftype == "C":
                    new_row[actual_name] = ""
                elif ftype == "L":
                    new_row[actual_name] = False
                elif ftype == "D":
                    new_row[actual_name] = dbf.Date()
                elif ftype == "T":
                    new_row[actual_name] = dbf.DateTime()
            for k, v in coerced_updates.items():
                if fmap[k.lower()][1] == "M" and v == "":
                    continue
                new_row[k] = v

            # Validate foreign keys & catalogs before appending
            validate_insert_row(work_dir, stem_lower, new_row, ctx)
            tbl.append(new_row)
            affected = 1
        else:
            raise ValueError(f"Acción no soportada: {action!r} (usa 'update', 'insert' o 'upsert')")
    finally:
        tbl.close()

    clear_nullflags_in_dbf(table_path)
    if inserted_pk is not None and op.get("save_as"):
        refs[str(op["save_as"])] = inserted_pk
    return table_path.name, affected, inserted_pk


def build_unidad_operations(
    *,
    unidad_index: int,
    modo: str,
    tipo_unidad: str,
    nombre_unidad: str,
    vinculado_a_unidad_id: int | dict[str, str] = 0,
    anio_construccion: int = 0,
    finca_registral: str = "",
    tomo: str = "",
    libro: str = "",
    folio: str = "",
    inscripcion: str = "",
    cru_idufir: str = "",
    regprop_id: str = "",
    ref_catastral_20: str = "",
    planta_ubicacion: str = "",
    puerta_numero: str = "",
    superficie_util_m2: float = 0.0,
    superficie_construida_m2: float = 0.0,
    superficie_catastral_m2: float = 0.0,
    grefcat_ref: dict[str, str] | int | None = None,
    gdocleg_ref: dict[str, str] | int | None = None,
    portal: str = "",
    visitado: bool = True,
    sitmeractu: str = "NB",
    sitmertend: str = "ES",
    ubicacion_relativa: str = "MEDIO",
    titulares_propios: list[dict[str, Any]] | None = None,
    cargas_texto: str = "",
    crear_teregis: bool = False,
    gterreno_id: int = 1,
    crear_gtestigo: bool | None = None,
    monorefcat: str = "",
) -> list[dict[str, Any]]:
    """Genera las operaciones atómicas para dar de alta una unidad en modo `anejo_vinculado` o `finca_independiente`.

    - `modo="anejo_vinculado"`: comparte `GDOCLEGID` con la finca padre, `VINCULADO = vinculado_a_unidad_id` (>0),
      crea `Usos`, `gDistri`, `Unid`, `uSuperfi`, `uInforme`, `Mercado`, `Coste`, `CosteC`, `SDISTRI`/`dDistri`.
    - `modo="finca_independiente"`: `VINCULADO = 0`, crea grupo propio en `Usos`, `gDistri` y `gTestigo` vacío,
      crea `GDocLeg`/`gDocLegD` propios si `titulares_propios` está informado, crea `TeRegis`/`RTeRegis` si
      `crear_teregis=True`, `gRefCat`/`FinCatas` si tiene ref. catastral propia, y todas las filas 1:1 obligatorias.
    """
    modo_l = modo.strip().lower()
    if modo_l not in {"anejo_vinculado", "finca_independiente"}:
        raise ValueError(f"modo inválido: {modo!r} (usa 'anejo_vinculado' o 'finca_independiente')")

    t_low = tipo_unidad.lower()
    is_garaje = "garaj" in t_low or "aparc" in t_low or "plaza" in t_low
    is_local = "local" in t_low or "comerc" in t_low
    is_vivienda = "vivien" in t_low or "piso" in t_low
    if is_local:
        uso_grupo, uso_nombre, tipusoid, gdistri_desc, triuso = "Comercial", "Local", "C", "G Comercial Local", "L"
    elif is_vivienda:
        uso_grupo, uso_nombre, tipusoid, gdistri_desc, triuso = "Residencial", "Piso", "R", "G Residencial Piso", "VP"
    elif is_garaje:
        uso_grupo, uso_nombre, tipusoid, gdistri_desc, triuso = "Anexo", "Garaje", "A", "G Anexo Garaje", "XX"
    else:
        uso_grupo, uso_nombre, tipusoid, gdistri_desc, triuso = "Anexo", "Trastero", "A", "G Anexo Trastero", "XX"

    ref_uso = f"unid_uso_{unidad_index}"
    ref_gdistri = f"unid_gdistri_{unidad_index}"
    ref_gtestigo = f"unid_gtestigo_{unidad_index}"
    ref_gdocleg = f"unid_gdocleg_{unidad_index}"
    ref_grefcat = f"unid_grefcat_{unidad_index}"
    ref_teregis = f"unid_teregis_{unidad_index}"
    ref_unid = f"unid_new_{unidad_index}"
    ref_sdistri = f"unid_sdistri_{unidad_index}"

    should_create_gtestigo = crear_gtestigo if crear_gtestigo is not None else (modo_l == "finca_independiente")
    if modo_l == "anejo_vinculado":
        vinc_val: int | dict[str, str] = vinculado_a_unidad_id if isinstance(vinculado_a_unidad_id, dict) else int(vinculado_a_unidad_id)
        is_vinculado = isinstance(vinc_val, dict) or vinc_val > 0
    else:
        vinc_val = 0
        is_vinculado = False

    sup_util = round(float(superficie_util_m2 or 0.0), 4)
    sup_cons = round(float(superficie_construida_m2 or 0.0), 4)
    sup_cat = round(float(superficie_catastral_m2 or 0.0), 4)
    sup_ado_cos = sup_cons or sup_cat or sup_util
    sup_ado_mer = sup_util or sup_cons or sup_cat

    ops: list[dict[str, Any]] = [
        # 1. Usos (upsert por USO + NOMBRE + TIPUSOID)
        {
            "table": "Usos.DBF",
            "action": "upsert",
            "upsert_by": ["USO", "NOMBRE", "TIPUSOID"],
            "save_as": ref_uso,
            "set": {
                "USO": uso_grupo,
                "NOMBRE": uso_nombre,
                "TIPUSOID": tipusoid,
                "ORDEN": 9999,
            },
        },
        # 2. gDistri propio por tipología
        {
            "table": "gDistri.DBF",
            "action": "upsert",
            "upsert_by": ["DESCRIPCIO"],
            "save_as": ref_gdistri,
            "set": {
                "DESCRIPCIO": gdistri_desc[:40],
                "CARPINTINT": "No hay" if tipusoid == "A" else "Madera barnizada estándar",
                "CARPINTEXT": (
                    "Rampa de acceso a garaje."
                    if is_garaje
                    else ("Puerta metálica / acceso comunitario." if tipusoid == "A" else "Aluminio lacado.")
                ),
            },
        },
    ]

    # 3. Grupo vacío en gTestigo (para finca_independiente o si se solicita explícitamente)
    if should_create_gtestigo:
        ops.append(
            {
                "table": "gTestigo.DBF",
                "action": "upsert",
                "upsert_by": ["DESCRIPCIO"],
                "save_as": ref_gtestigo,
                "set": {
                    "DESCRIPCIO": gdistri_desc[:40],
                    "TRIUSO": triuso,
                    "ORDEN": 1 + unidad_index,
                },
            }
        )

    # 4. GDocLeg + gDocLegD propios si es finca independiente con titulares diferenciados
    use_own_gdocleg = False
    if modo_l == "finca_independiente" and titulares_propios:
        use_own_gdocleg = True
        tit_lines = [
            f"DOCUMENTO DE IDENTIFICACIÓN: {t.get('nif', '') or 'No consta'}\r"
            f"Propietario: {t.get('nombre', '')}\r"
            f"Tipo de Propiedad: {t.get('derecho_label', 'Pleno Dominio')}\r"
            f"% Propiedad: {float(t.get('porcentaje', 100.0)):.2f}"
            for t in titulares_propios
            if str(t.get("nombre", "")).strip()
        ]
        gdl_set: dict[str, Any] = {
            "DESCRIPCIO": f"G Legal {nombre_unidad}"[:40],
            "TIPOPROPI": (titulares_propios[0].get("derecho_label", "Pleno Dominio") if titulares_propios else "Pleno Dominio")[:15],
            "CUMNORURB": "1",
        }
        if tit_lines:
            gdl_set["PROPIETARI"] = "\r\n".join(tit_lines)
        if cargas_texto.strip():
            gdl_set["OTRASCARDL"] = cargas_texto.strip()
        ops.append({"table": "GDocLeg.DBF", "action": "insert", "save_as": ref_gdocleg, "set": gdl_set})
        for t in titulares_propios:
            if not str(t.get("nombre", "")).strip():
                continue
            gdld_set: dict[str, Any] = {
                "GDOCLEGID": {"ref": ref_gdocleg},
                "PROPIETARI": str(t["nombre"]).strip(),
                "NIFPROPIET": str(t.get("nif", "")).strip()[:15],
                "PORCPROPIE": round(float(t.get("porcentaje", 100.0)), 2),
                "PORCPROREA": round(float(t.get("porcentaje", 100.0)), 2),
                "TIPOPROPI": str(t.get("derecho_code", "PLEDO")).strip()[:5],
            }
            if str(t.get("caracter", "")).strip():
                gdld_set["TIPOTITULO"] = str(t["caracter"]).strip()[:40]
            ops.append({"table": "gDocLegD.DBF", "action": "insert", "set": gdld_set})

    # 5. gRefCat propio si es finca independiente con parcela 14 nueva
    rc_clean = ref_catastral_20.strip().replace(" ", "").upper()
    effective_grefcat = grefcat_ref
    if modo_l == "finca_independiente" and len(rc_clean) >= 14 and rc_clean.isalnum() and grefcat_ref is None:
        parcela14 = rc_clean[:14]
        ops.append(
            {
                "table": "gRefCat.DBF",
                "action": "upsert",
                "upsert_by": ["REFCATASTR"],
                "save_as": ref_grefcat,
                "set": {
                    "REFCATASTR": parcela14,
                    "METODO": 1,
                    "DESCRIPCIO": f"RefCat{parcela14}"[:40],
                },
            }
        )
        effective_grefcat = {"ref": ref_grefcat}

    # 6. TeRegis + RTeRegis propios si es finca independiente con finca registral distinta
    if modo_l == "finca_independiente" and crear_teregis and finca_registral.strip():
        tr_set: dict[str, Any] = {
            "DESTERREG": f"Finca {finca_registral.strip()}"[:40],
            "FINCA": finca_registral.strip()[:10],
            "ORDEN": 99999,
        }
        if regprop_id.strip():
            tr_set["REGPROPID"] = regprop_id.strip()[:5]
        if tomo.strip():
            tr_set["TOMO"] = tomo.strip()[:4]
        if libro.strip():
            tr_set["LIBRO"] = libro.strip()[:4]
        if folio.strip():
            tr_set["FOLIO"] = folio.strip()[:4]
        if inscripcion.strip():
            tr_set["INSCRIPCIO"] = inscripcion.strip()[:5]
        if cru_idufir.strip():
            tr_set["IDUFIR"] = cru_idufir.strip()[:20]
        if rc_clean:
            tr_set["REFCATAST"] = rc_clean[:20]
        ops.append({"table": "TeRegis.DBF", "action": "upsert", "upsert_by": ["FINCA"], "save_as": ref_teregis, "set": tr_set})
        ops.append(
            {
                "table": "RTeRegis.DBF",
                "action": "upsert",
                "upsert_by": ["GTERRENOID", "TEREGISID"],
                "set": {"GTERRENOID": gterreno_id, "TEREGISID": {"ref": ref_teregis}},
            }
        )

    # 7. Unid de la nueva unidad
    use_mercado = is_garaje or is_local or is_vivienda
    unid_set: dict[str, Any] = {
        "NOMBREUNI": (nombre_unidad.strip() or f"{uso_nombre} {unidad_index}")[:30],
        "ORDEN": 9999 if modo_l == "finca_independiente" else (1 + unidad_index),
        "VINCULADO": vinc_val,
        "USOID": {"ref": ref_uso},
        "GDISTRIID": {"ref": ref_gdistri},
        "USOPPALEDI": "C" if is_local else "R",
        "TIPOMODULO": "M" if use_mercado else "C",
        "TIPOMODHET": "M" if use_mercado else "C",
    }
    if should_create_gtestigo:
        unid_set["GTESTIGOID"] = {"ref": ref_gtestigo}
    if use_own_gdocleg:
        unid_set["GDOCLEGID"] = {"ref": ref_gdocleg}
    elif gdocleg_ref is not None:
        unid_set["GDOCLEGID"] = gdocleg_ref
    if use_mercado:
        unid_set["METCOMPARA"] = 1
    if anio_construccion > 0:
        unid_set["ANOCONSTRU"] = int(anio_construccion)
    if finca_registral.strip():
        unid_set["FINCA"] = finca_registral.strip()[:10]
    if tomo.strip():
        unid_set["TOMO"] = tomo.strip()[:4]
    if libro.strip():
        unid_set["LIBRO"] = libro.strip()[:4]
    if folio.strip():
        unid_set["FOLIO"] = folio.strip()[:4]
    if inscripcion.strip():
        unid_set["INSCRIPCIO"] = inscripcion.strip()[:5]
    if cru_idufir.strip():
        unid_set["IDUFIR"] = cru_idufir.strip()[:20]
    if rc_clean:
        unid_set["REFCATASTR"] = rc_clean[:50]
    if monorefcat.strip():
        unid_set["MONOREFCAT"] = monorefcat.strip()[:5]
    if effective_grefcat is not None:
        unid_set["GREFCATID"] = effective_grefcat
    if sup_ado_cos > 0:
        unid_set["SUPADOCOS"] = sup_ado_cos
    if sup_ado_mer > 0:
        unid_set["SUPADOMER"] = sup_ado_mer
        unid_set["SUPADOTAS"] = sup_ado_mer if use_mercado else sup_ado_cos
        unid_set["SUPADOT100"] = unid_set["SUPADOTAS"]

    ops.append({"table": "Unid.DBF", "action": "insert", "save_as": ref_unid, "set": unid_set})

    # 8. Filas 1:1 obligatorias para OMOTOR.DAMECURSORARBOL
    usup_set: dict[str, Any] = {"UNIDADID": {"ref": ref_unid}}
    if sup_util > 0:
        usup_set["REGUTIL"] = sup_util
        usup_set["UTIL"] = sup_util
    if sup_cons > 0:
        usup_set["REGCONSTRU"] = sup_cons
        usup_set["CONSTPRIVA"] = sup_cons
        usup_set["CONSTPP"] = sup_cons
    if sup_cat > 0:
        usup_set["CONSCATAS"] = sup_cat
    ops.append({"table": "uSuperfi.DBF", "action": "insert", "set": usup_set})

    uinf_set: dict[str, Any] = {
        "UNIDADID": {"ref": ref_unid},
        "VISITINTER": 1 if visitado else 0,
        "SITMERACTU": sitmeractu,
        "SITMERTEND": sitmertend,
        "UBICARELAT": ubicacion_relativa,
        "COEFACTU": 1.0,
    }
    if portal.strip():
        uinf_set["PORTAL"] = portal.strip()[:5]
    if planta_ubicacion.strip():
        uinf_set["PISO"] = planta_ubicacion.strip()[:3]
    if puerta_numero.strip():
        uinf_set["PUERTA"] = puerta_numero.strip()[:5]
    ops.append({"table": "uInforme.DBF", "action": "insert", "set": uinf_set})

    merc_set: dict[str, Any] = {
        "UNIDADID": {"ref": ref_unid},
        "USOREGISTR": tipusoid,
        "CALIDADCON": "NORMA",
        "ACABADOS": "NORMA",
        "ALTURAPLAN": "SOTAN" if ("sótano" in planta_ubicacion.lower() or "sotano" in planta_ubicacion.lower()) else ("0" if is_local else "BAJO"),
    }
    ops.append({"table": "Mercado.DBF", "action": "insert", "set": merc_set})
    ops.append({"table": "Coste.DBF", "action": "insert", "set": {"UNIDADID": {"ref": ref_unid}}})
    ops.append({"table": "CosteC.DBF", "action": "insert", "set": {"UNIDADID": {"ref": ref_unid}}})

    # 9. Distribución mínima en SDISTRI + dDistri
    planta_label = planta_ubicacion.strip() or ("Sótano" if is_garaje else ("Planta Baja" if is_local else "Bajo cubierta / Sótano"))
    ops.append(
        {
            "table": "SDISTRI.DBF",
            "action": "upsert",
            "upsert_by": ["GDISTRIID", "PLANTA"],
            "save_as": ref_sdistri,
            "set": {
                "GDISTRIID": {"ref": ref_gdistri},
                "PLANTA": planta_label[:40],
                "DESCRIPLAN": f"{uso_nombre} vinculado." if is_vinculado else f"{uso_nombre}.",
                "DESCIMANU": 1,
            },
        }
    )
    dd_set: dict[str, Any] = {
        "GDISTRIID": {"ref": ref_gdistri},
        "SDISTRIID": {"ref": ref_sdistri},
        "ESTANCIA": uso_nombre[:20],
        "PAVIMENTOS": "Hormigón continuo" if tipusoid == "A" else "Cerámico",
        "PAREDES": "Pintura",
        "TECHOS": "Pintura",
        "NUMESTANCI": 1,
    }
    if sup_util > 0:
        dd_set["SUPERESTAN"] = sup_util
    ops.append({"table": "dDistri.DBF", "action": "upsert", "upsert_by": ["GDISTRIID", "SDISTRIID", "ESTANCIA"], "set": dd_set})

    # 10. FinCatas si tiene ref catastral propia de 14..20 chars
    if rc_clean and 14 <= len(rc_clean) <= 20 and rc_clean.isalnum():
        ops.append(
            {
                "table": "FinCatas.DBF",
                "action": "upsert",
                "upsert_by": ["UNIDADID"],
                "set": {
                    "UNIDADID": {"ref": ref_unid},
                    "TEREGISID": 0,
                    "REFCATAST": rc_clean,
                },
            }
        )

    return ops


def build_anejo_operations(
    *,
    anejo_index: int,
    tipo_anejo: str,
    nombre_unidad: str,
    vinculado_a_unidad_id: int,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Wrapper retrocompatible sobre `build_unidad_operations(modo='anejo_vinculado')`."""
    return build_unidad_operations(
        unidad_index=anejo_index,
        modo="anejo_vinculado",
        tipo_unidad=tipo_anejo,
        nombre_unidad=nombre_unidad,
        vinculado_a_unidad_id=vinculado_a_unidad_id,
        **kwargs,
    )


def apply_nuevo_nnro(work_dir: Path, nuevo_nnro: str) -> dict[str, Any]:
    """Safely renumber Identif.NNRO (and NUMEXPEDIE/REFINICIAL) for collision-free testing."""
    nnro_clean = nuevo_nnro.strip().zfill(6)[:6]
    identif_path = find_table_file(work_dir, "Identif.DBF")
    tbl = dbf.Table(str(identif_path), codepage="cp1252")
    tbl.open(mode=dbf.READ_WRITE)
    changes: dict[str, Any] = {}
    try:
        rec = tbl[0]
        old_nnro = str(rec["NNRO"]).strip()
        old_ref = str(rec["REFINICIAL"]).strip()
        old_numexp = str(rec["NUMEXPEDIE"]).strip()
        emp = str(rec["EMPRESA"]).strip()
        deleg = str(rec["DELEGACIO"]).strip()
        anro = str(rec["ANRO"]).strip()
        supl = str(rec["SUPL"]).strip()

        updates: dict[str, Any] = {"NNRO": nnro_clean}
        if old_ref:
            new_ref = f"{emp}{deleg}{anro}{nnro_clean}{supl}00"[:18]
            updates["REFINICIAL"] = new_ref
        if old_numexp:
            new_numexp = f"{nnro_clean.lstrip('0') or nnro_clean}-{supl}"
            updates["NUMEXPEDIE"] = new_numexp

        dbf.write(rec, **updates)
        changes = {"old_nnro": old_nnro, "updates": updates}
    finally:
        tbl.close()
    clear_nullflags_in_dbf(identif_path)
    return changes


def _clean_cp1252_text(text: str) -> str:
    """Normaliza texto para que sea 100% codificable en cp1252 sin pérdida silenciosa."""
    s = str(text or "")
    out_chars: list[str] = []
    for ch in s:
        try:
            ch.encode("cp1252")
            out_chars.append(ch)
        except UnicodeEncodeError:
            out_chars.append("_")
    return "".join(out_chars)


def _clean_attachment_filename(original_name: str, max_len: int = 180) -> str:
    """Limpia un nombre de archivo original a minúsculas válido para ZIP/Windows/cp1252."""
    p = Path(original_name)
    stem = _clean_cp1252_text(p.stem).lower().strip()
    ext = _clean_cp1252_text(p.suffix).lower().strip()
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" .")
    if not stem:
        stem = "adjunto"
    if not ext:
        ext = ".bin"
    max_stem = max(8, max_len - len(ext))
    if len(stem) > max_stem:
        stem = stem[:max_stem].rstrip(" .")
    return f"{stem}{ext}"


def _resolve_identif_prefix21(identif_row: dict[str, Any]) -> tuple[str, str]:
    """Construye el prefijo de 21 dígitos `<CODTAS:5><REF16:16>` y devuelve `(prefix21, empresa2)`.

    Si `REFINICIAL` ya trae >= 16 dígitos/caracteres (caso estándar TASA), usa `REFINICIAL[:16]`.
    Si `REFINICIAL` está vacío o incompleto (<16), sintetiza `<EMP:2><DELEG:2><ANRO:4><NNRO:6><SUPL:2>`.
    """
    codtas_raw = re.sub(r"\s+", "", str(identif_row.get("CODTAS") or ""))
    codtas5 = codtas_raw.zfill(5)[:5]

    emp_raw = str(identif_row.get("EMPRESA") or "").strip()
    if not emp_raw:
        soctas = int(identif_row.get("SOCTASCOD") or 0)
        emp_raw = f"{soctas:02d}"
    empresa2 = emp_raw.zfill(2)[:2]

    ref_raw = re.sub(r"\s+", "", str(identif_row.get("REFINICIAL") or ""))
    if len(ref_raw) >= 16:
        ref16 = ref_raw[:16]
    else:
        deleg = re.sub(r"\s+", "", str(identif_row.get("DELEGACIO") or "")).zfill(2)[:2]
        anro = re.sub(r"\s+", "", str(identif_row.get("ANRO") or str(datetime.now().year))).zfill(4)[:4]
        nnro = re.sub(r"\s+", "", str(identif_row.get("NNRO") or "")).zfill(6)[:6]
        supl = re.sub(r"\s+", "", str(identif_row.get("SUPL") or deleg)).zfill(2)[:2]
        ref16 = f"{empresa2}{deleg}{anro}{nnro}{supl}"[:16].ljust(16, "0")

    return f"{codtas5}{ref16}", empresa2


def _process_photo_bytes(src_path: Path, rule: dict[str, Any]) -> tuple[bytes, tuple[int, int]]:
    """Redimensiona y comprime una fotografía a JPEG respetando la regla de `AUXIMAG.DBF` (o fallback)."""
    max_w = max(64, int(rule.get("max_ancho") or 1200))
    max_h = max(64, int(rule.get("max_largo") or 1200))
    escala = bool(rule.get("escala", True))
    color_bpp = int(rule.get("color_bpp") or 24)
    quality = max(45, min(95, int(rule.get("calidad_jpeg") or 80)))

    with Image.open(src_path) as im:
        im = ImageOps.exif_transpose(im)
        if color_bpp == 8:
            im = im.convert("L")
        elif im.mode != "RGB":
            im = im.convert("RGB")
        if escala and (im.width > max_w or im.height > max_h):
            im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue(), im.size


def _resolve_unidad_id(unidad_ref: Any, work_dir: Path, refs: dict[str, Any]) -> int:
    """Resuelve `unidad_ref` (int, `{'ref': ...}`, clave en `refs` o nombre de unidad) a `UNIDADID`."""
    if unidad_ref is None or unidad_ref == "" or unidad_ref == 0:
        return 0
    if isinstance(unidad_ref, dict) and "ref" in unidad_ref:
        ref_key = str(unidad_ref["ref"])
        return int(refs.get(ref_key, 0))
    if isinstance(unidad_ref, int):
        valid_ids = {int(r["UNIDADID"]) for r in read_dbf_rows(work_dir, "Unid.DBF")}
        return unidad_ref if unidad_ref in valid_ids else 0
    s = str(unidad_ref).strip()
    if not s:
        return 0
    if s.isdigit():
        uid_int = int(s)
        valid_ids = {int(r["UNIDADID"]) for r in read_dbf_rows(work_dir, "Unid.DBF")}
        return uid_int if uid_int in valid_ids else 0
    if s in refs:
        return int(refs[s])
    # Buscar por coincidencia exacta o parcial con Unid.NOMBREUNI
    unid_rows = read_dbf_rows(work_dir, "Unid.DBF")
    s_low = s.lower()
    for r in unid_rows:
        if str(r.get("NOMBREUNI") or "").strip().lower() == s_low:
            return int(r["UNIDADID"])
    for r in unid_rows:
        nom = str(r.get("NOMBREUNI") or "").strip().lower()
        if nom and (s_low in nom or nom in s_low):
            return int(r["UNIDADID"])
    return 0


def _parse_vfp_datetime_opt(raw_date: Any) -> datetime | None:
    if isinstance(raw_date, datetime):
        return raw_date
    s = str(raw_date or "").strip()
    if not s:
        return None
    if len(s) >= 10 and s[4:5] == "-" and s[7:8] == "-":
        try:
            return datetime.fromisoformat(s[:19] if "T" in s else f"{s[:10]}T00:00:00")
        except ValueError:
            return None
    return None


def apply_adjuntos(
    work_dir: Path,
    adjuntos: list[dict[str, Any]],
    ctx: CatalogContext,
    refs: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str], bool]:
    """Inserta adjuntos en `Imagenes.DBF` en modo estrictamente APPEND_ONLY y genera los ficheros en `work_dir`."""
    active_items = [a for a in adjuntos if a.get("incluir", True)]
    if not active_items:
        return [], [], False

    identif_rows = read_dbf_rows(work_dir, "Identif.DBF")
    if not identif_rows:
        raise LookupError("Identif.DBF está vacío; no se pueden adjuntar imágenes/documentos.")
    identif_row = identif_rows[0]
    identif_id = int(identif_row["IDENTIFID"])
    prefix21, empresa2 = _resolve_identif_prefix21(identif_row)

    imagenes_path = find_table_file(work_dir, "Imagenes.DBF")
    existing_rows = read_dbf_rows(work_dir, "Imagenes.DBF")

    max_id = max((int(r.get("IMAGENID") or 0) for r in existing_rows), default=0)
    existing_has_portada = any(int(r.get("PORTADA") or 0) == 1 for r in existing_rows)
    max_orden_by_tipo: dict[int, int] = {1: 0, 7: 0}
    for r in existing_rows:
        t_img = int(r.get("TIPOIMAGEN") or 0)
        ord_val = int(r.get("ORDEN") or 0)
        if t_img in max_orden_by_tipo and 0 < ord_val < 999 and ord_val > max_orden_by_tipo[t_img]:
            max_orden_by_tipo[t_img] = ord_val

    # Procesar primero portada (FOTPA -> ORDEN=1), luego mapas PLSIT (ORDEN=2..5), luego fotos y docs
    def _sort_key(item: dict[str, Any]) -> tuple[int, int]:
        t = int(item.get("tipo_imagen") if item.get("tipo_imagen") is not None else 1)
        clas = str(item.get("clasifica") or "").strip().upper()
        is_port = 1 if (t == 1 and int(item.get("portada") or 0) == 1) else 0
        ord_hint = int(item.get("orden") or 0)
        if t == 1 and is_port:
            return (0, ord_hint)
        if t == 1 and clas == "PLSIT":
            return (1, ord_hint)
        if t == 1:
            return (2, ord_hint)
        if t == 7:
            return (3, ord_hint)
        return (4, ord_hint)

    ordered_items = sorted(active_items, key=_sort_key)

    iso_year, iso_week, _ = datetime.now().isocalendar()
    rel_dir = f".\\imagenes\\{iso_year}\\S{iso_week:02d}"

    added_records: list[dict[str, Any]] = []
    added_files: list[str] = []
    portada_assigned = existing_has_portada
    has_added_photo = False
    has_added_doc = False

    tbl = dbf.Table(str(imagenes_path), codepage="cp1252")
    tbl.open(mode=dbf.READ_WRITE)
    try:
        fmap = parse_dbf_field_specs(tbl)
        col_imagen_len = fmap["imagen"][2] if "imagen" in fmap else 254

        for item in ordered_items:
            ruta_raw = str(item.get("ruta_local") or "").strip()
            if not ruta_raw:
                raise ValueError(f"Adjunto sin `ruta_local`: {item}")
            src_path = Path(ruta_raw)
            if not src_path.is_file():
                raise FileNotFoundError(f"Archivo adjunto no encontrado en disco: {src_path.as_posix()}")

            tipo_imagen = int(item.get("tipo_imagen") if item.get("tipo_imagen") is not None else 1)
            if tipo_imagen not in {0, 1, 7}:
                raise ValueError(f"tipo_imagen inválido: {tipo_imagen!r} (permitidos: 0, 1, 7).")

            req_portada = bool(int(item.get("portada") or 0) == 1)
            portada_flag = 0
            clasifica_in = str(item.get("clasifica") or "").strip().upper()
            if tipo_imagen == 1 and req_portada and not portada_assigned:
                portada_flag = 1
                portada_assigned = True
                if not clasifica_in or clasifica_in == "FOTOS":
                    clasifica_in = "FOTPA"
            elif tipo_imagen == 1 and clasifica_in == "FOTPA" and not portada_assigned:
                portada_flag = 1
                portada_assigned = True

            clasifica = ctx.validate_clasimagen(clasifica_in, tipo_imagen)

            max_id += 1
            imagen_id = max_id
            prefix26 = f"{prefix21}{imagen_id:05d}"

            img_dims: tuple[int, int] | None = None
            scaling_used: str = ""
            if tipo_imagen == 1:
                rule = ctx.get_image_scaling_rule(empresa2, clasifica)
                file_bytes, img_dims = _process_photo_bytes(src_path, rule)
                scaling_used = rule.get("source", "")
                basename = f"{prefix26}.jpg"
                has_added_photo = True
            else:
                file_bytes = src_path.read_bytes()
                max_clean_len = max(24, col_imagen_len - len(rel_dir) - 1 - len(prefix26) - 1)
                clean_orig = _clean_attachment_filename(src_path.name, max_len=max_clean_len)
                basename = f"{prefix26}_{clean_orig}"
                has_added_doc = True

            dest_path = work_dir / basename
            dest_path.write_bytes(file_bytes)
            added_files.append(basename)

            rel_imagen_path = f"{rel_dir}\\{basename}"
            tamano_mb = round(len(file_bytes) / 1_000_000.0, 2)

            if tipo_imagen == 0:
                orden_val = 999
            else:
                max_orden_by_tipo[tipo_imagen] = max_orden_by_tipo.get(tipo_imagen, 0) + 1
                orden_val = max_orden_by_tipo[tipo_imagen]

            unidad_id = _resolve_unidad_id(item.get("unidad_ref"), work_dir, refs)
            fec_nota = _parse_vfp_datetime_opt(item.get("fecnotasim"))
            descri = _clean_cp1252_text(str(item.get("descri") or src_path.stem).strip())

            # Inicializar TODOS los campos de la cabecera real (25 o 26 cols) sin NULL
            new_row: dict[str, Any] = {}
            for actual_name, ftype, _, fdec in fmap.values():
                if ftype == "I":
                    new_row[actual_name] = 0
                elif ftype in ("N", "F", "B"):
                    new_row[actual_name] = 0.0 if fdec > 0 else 0
                elif ftype == "C":
                    new_row[actual_name] = ""
                elif ftype == "L":
                    new_row[actual_name] = False
                elif ftype == "D":
                    new_row[actual_name] = dbf.Date()
                elif ftype == "T":
                    new_row[actual_name] = dbf.DateTime()

            field_values: dict[str, Any] = {
                "identifid": identif_id,
                "imagenid": imagen_id,
                "descri": descri,
                "imagen": rel_imagen_path,
                "compres": "",
                "tipoimagen": tipo_imagen,
                "alto": 0,
                "ancho": 0,
                "tipo": "",
                "orden": orden_val,
                "clasifica": clasifica,
                "tipoplasit": 0,
                "planta": 0,
                "tamano": tamano_mb,
                "unidadid": unidad_id,
                "teregisid": 0,
                "portada": portada_flag,
                "imagenxml": DEFAULT_IMAGEN_XML,
            }
            if fec_nota is not None:
                field_values["fecnotasim"] = fec_nota

            for kl, raw_v in field_values.items():
                if kl not in fmap:
                    continue
                actual_name, ftype, flen, fdec = fmap[kl]
                if ftype == "M" and raw_v == "":
                    continue
                new_row[actual_name] = coerce_value(raw_v, ftype, flen, fdec)

            tbl.append(new_row)
            added_records.append(
                {
                    "imagen_id": imagen_id,
                    "archivo_origen": src_path.name,
                    "basename_zip": basename,
                    "imagen_dbf": rel_imagen_path,
                    "descri": descri,
                    "tipo_imagen": tipo_imagen,
                    "clasifica": clasifica,
                    "orden": orden_val,
                    "portada": portada_flag,
                    "unidad_id": unidad_id,
                    "tamano_mb": tamano_mb,
                    "bytes": len(file_bytes),
                    "dimensiones_px": list(img_dims) if img_dims else None,
                    "regla_escalado": scaling_used,
                }
            )
    finally:
        tbl.close()

    clear_nullflags_in_dbf(imagenes_path)

    # Actualizar flags Identif.FOTOS / Identif.FICHEROS si procede
    identif_updated = False
    identif_flags: dict[str, int] = {}
    if has_added_photo and int(identif_row.get("FOTOS") or 0) == 0:
        identif_flags["FOTOS"] = 1
    if has_added_doc and int(identif_row.get("FICHEROS") or 0) == 0:
        identif_flags["FICHEROS"] = 1
    if identif_flags:
        identif_path = find_table_file(work_dir, "Identif.DBF")
        id_tbl = dbf.Table(str(identif_path), codepage="cp1252")
        id_tbl.open(mode=dbf.READ_WRITE)
        try:
            id_fmap = parse_dbf_field_specs(id_tbl)
            upd = {id_fmap[k.lower()][0]: v for k, v in identif_flags.items() if k.lower() in id_fmap}
            if upd:
                dbf.write(id_tbl[0], **upd)
                identif_updated = True
        finally:
            id_tbl.close()
        if identif_updated:
            clear_nullflags_in_dbf(identif_path)

    return added_records, added_files, identif_updated


def patch_tas(
    input_tas: Path,
    patch_spec: dict[str, Any],
    output_tas: Path,
    nuevo_nnro: str | None = None,
) -> dict[str, Any]:
    if not input_tas.exists():
        raise FileNotFoundError(f"No existe el .tas de entrada: {input_tas}")

    ctx = CatalogContext()
    refs: dict[str, Any] = {}
    touched_tables: set[str] = set()
    applied_ops: list[dict[str, Any]] = []
    added_adjuntos: list[dict[str, Any]] = []
    added_files: list[str] = []

    with tempfile.TemporaryDirectory(prefix="tas_patch_", dir=str(ROOT / "output")) as tmp_str:
        work_dir = Path(tmp_str) / "pkg"
        work_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(input_tas, "r") as zf_in:
            orig_names = [i.filename for i in zf_in.infolist()]
            zf_in.extractall(work_dir)

        for op in patch_spec.get("operations", []):
            fname, affected, pk_val = apply_operation(work_dir, op, ctx, refs)
            touched_tables.add(fname)
            applied_ops.append(
                {
                    "table": fname,
                    "action": op.get("action", "update"),
                    "rows_affected": affected,
                    "inserted_pk": pk_val,
                    "fields": list(op["set"].keys()),
                }
            )

        nnro_info = None
        if nuevo_nnro:
            nnro_info = apply_nuevo_nnro(work_dir, nuevo_nnro)
            touched_tables.add("Identif.DBF")

        # Adjuntos en modo APPEND_ONLY (después de aplicar operaciones y posible nuevo_nnro)
        raw_adjuntos = patch_spec.get("adjuntos") or []
        if raw_adjuntos:
            added_adjuntos, added_files, identif_flags_upd = apply_adjuntos(work_dir, raw_adjuntos, ctx, refs)
            if added_adjuntos:
                touched_tables.add("Imagenes.DBF")
            if identif_flags_upd:
                touched_tables.add("Identif.DBF")

        # Repack flat-root ZIP_DEFLATED preserving exact original entry order + nuevos adjuntos planos
        output_tas.parent.mkdir(parents=True, exist_ok=True)
        orig_set = set(orig_names)
        with zipfile.ZipFile(output_tas, "w", compression=zipfile.ZIP_DEFLATED) as zf_out:
            for name in orig_names:
                fp = work_dir / name
                if fp.is_file():
                    zf_out.write(fp, arcname=name)
            for new_name in added_files:
                if new_name in orig_set:
                    continue
                fp = work_dir / new_name
                if fp.is_file():
                    zf_out.write(fp, arcname=new_name)

    return {
        "input_tas": input_tas.as_posix(),
        "output_tas": output_tas.as_posix(),
        "touched_tables": sorted(touched_tables),
        "applied_ops": applied_ops,
        "added_adjuntos": added_adjuntos,
        "added_files": added_files,
        "refs": refs,
        "nuevo_nnro": nnro_info,
    }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_key_integrity(pkg_dir: Path, ctx: CatalogContext) -> dict[str, Any]:
    """Verify PK uniqueness/correlativity, FK links, catalog codes, and 0 NULL bits via dbfread."""
    identif_rows = read_dbf_rows(pkg_dir, "Identif.DBF")
    assert len(identif_rows) == 1, f"Se esperaba 1 fila en Identif.DBF, encontradas {len(identif_rows)}"
    identif_id = int(identif_rows[0]["IDENTIFID"])
    empresa = str(identif_rows[0]["EMPRESA"]).strip()
    provinciid = str(identif_rows[0]["PROVINCIID"]).strip()

    unid_rows = read_dbf_rows(pkg_dir, "Unid.DBF")
    unid_ids = {int(r["UNIDADID"]) for r in unid_rows}
    gdistri_ids = {int(r["GDISTRIID"]) for r in read_dbf_rows(pkg_dir, "gDistri.DBF")}
    gterreno_ids = {int(r["GTERRENOID"]) for r in read_dbf_rows(pkg_dir, "gTerreno.DBF")}

    grefcat_rows = read_dbf_rows(pkg_dir, "gRefCat.DBF")
    grefcat_ids = {int(r["GREFCATID"]) for r in grefcat_rows}
    fincatas_rows = read_dbf_rows(pkg_dir, "FinCatas.DBF")
    teregis_rows = read_dbf_rows(pkg_dir, "TeRegis.DBF")
    teregis_ids = {int(r["TEREGISID"]) for r in teregis_rows}
    rteregis_rows = read_dbf_rows(pkg_dir, "RTeRegis.DBF")
    sdistri_rows = read_dbf_rows(pkg_dir, "SDISTRI.DBF")
    sdistri_pairs = {(int(r["GDISTRIID"]), int(r["SDISTRIID"])) for r in sdistri_rows}
    ddistri_rows = read_dbf_rows(pkg_dir, "dDistri.DBF")
    tmrespu_rows = read_dbf_rows(pkg_dir, "tmRespu.DBF")
    adverten_rows = read_dbf_rows(pkg_dir, "Adverten.DBF")
    gdocleg_ids = {int(r["GDOCLEGID"]) for r in read_dbf_rows(pkg_dir, "GDocLeg.DBF")}
    gdoclegd_rows = read_dbf_rows(pkg_dir, "gDocLegD.DBF")
    gclimati_rows = read_dbf_rows(pkg_dir, "gClimati.DBF")

    checks: list[str] = []

    def check_table_pk_and_identif(name: str, rows: list[dict[str, Any]], pk_col: str) -> None:
        seen: list[int] = []
        for idx, r in enumerate(rows, 1):
            assert int(r["IDENTIFID"]) == identif_id, f"{name}[{idx}]: IDENTIFID={r['IDENTIFID']} != {identif_id}"
            pkv = int(r[pk_col])
            assert pkv >= 1, f"{name}[{idx}]: {pk_col}={pkv} inválido"
            seen.append(pkv)
            nf = r.get("_NullFlags") or r.get("_NULLFLAGS")
            assert not (nf and any(b != 0 for b in nf)), f"{name}[{idx}]: _NullFlags no cero ({nf.hex()})"
        assert len(seen) == len(set(seen)), f"{name}: PK duplicada en {pk_col}: {seen}"
        if seen:
            checks.append(f"{name}: {len(rows)} fila(s), {pk_col}={seen}, IDENTIFID={identif_id}, _NullFlags=0")

    check_table_pk_and_identif("tmRespu.DBF", tmrespu_rows, "TMRESPUID")
    for r in tmrespu_rows:
        ctx.validate_tmrespu(
            str(r["TMINDICEID"]),
            int(r["TMSECCIOID"]),
            int(r["TMOBJETOID"]),
            int(r["TMRESRAPID"]),
            str(r.get("OTRARESPU") or ""),
            str(r.get("TMADICION") or ""),
        )

    check_table_pk_and_identif("gRefCat.DBF", grefcat_rows, "GREFCATID")
    for r in unid_rows:
        gid = int(r["GREFCATID"])
        if gid > 0:
            assert gid in grefcat_ids, f"Unid.GREFCATID={gid} no existe en gRefCat.DBF"

    check_table_pk_and_identif("FinCatas.DBF", fincatas_rows, "FINCATASID")
    for r in fincatas_rows:
        uid, tid = int(r["UNIDADID"]), int(r["TEREGISID"])
        assert uid > 0 or tid > 0, "FinCatas sin UNIDADID ni TEREGISID"
        if uid > 0:
            assert uid in unid_ids, f"FinCatas.UNIDADID={uid} no existe en Unid.DBF"
        if tid > 0:
            assert tid in teregis_ids, f"FinCatas.TEREGISID={tid} no existe en TeRegis.DBF"

    check_table_pk_and_identif("TeRegis.DBF", teregis_rows, "TEREGISID")
    for r in teregis_rows:
        ctx.validate_regprop(str(r["REGPROPID"]), provinciid=provinciid)
        gid = int(r["GREFCATID"])
        if gid > 0:
            assert gid in grefcat_ids, f"TeRegis.GREFCATID={gid} no existe en gRefCat.DBF"

    check_table_pk_and_identif("RTeRegis.DBF", rteregis_rows, "RTEREGISID")
    for r in rteregis_rows:
        assert int(r["GTERRENOID"]) in gterreno_ids, f"RTeRegis.GTERRENOID={r['GTERRENOID']} no existe en gTerreno.DBF"
        assert int(r["TEREGISID"]) in teregis_ids, f"RTeRegis.TEREGISID={r['TEREGISID']} no existe en TeRegis.DBF"

    check_table_pk_and_identif("SDISTRI.DBF", sdistri_rows, "SDISTRIID")
    for r in sdistri_rows:
        assert int(r["GDISTRIID"]) in gdistri_ids, f"SDISTRI.GDISTRIID={r['GDISTRIID']} no existe en gDistri.DBF"

    check_table_pk_and_identif("dDistri.DBF", ddistri_rows, "DDISTRIID")
    for r in ddistri_rows:
        pair = (int(r["GDISTRIID"]), int(r["SDISTRIID"]))
        assert pair[0] in gdistri_ids, f"dDistri.GDISTRIID={pair[0]} no existe en gDistri.DBF"
        assert pair in sdistri_pairs, f"dDistri (GDISTRIID, SDISTRIID)={pair} no existe en SDISTRI.DBF"

    check_table_pk_and_identif("Adverten.DBF", adverten_rows, "ADVERTENID")
    for r in adverten_rows:
        assert str(r["AUTOMANUAL"]).strip() in {"M", "A"}, f"Adverten.AUTOMANUAL inválido: {r['AUTOMANUAL']!r}"
        ctx.validate_auxadver(int(r["AUXADVERID"]), empresa=empresa)

    check_table_pk_and_identif("gDocLegD.DBF", gdoclegd_rows, "GDOCLEGDID")
    for r in gdoclegd_rows:
        assert int(r["GDOCLEGID"]) in gdocleg_ids, f"gDocLegD.GDOCLEGID={r['GDOCLEGID']} no existe en GDocLeg.DBF"

    check_table_pk_and_identif("gClimati.DBF", gclimati_rows, "GCLIMATIID")

    # Verify all Unid rows (including created annexes) and their 1:1 child tables
    usos_ids = {int(r["USOID"]) for r in read_dbf_rows(pkg_dir, "Usos.DBF")}
    gtestigo_ids = {int(r["GTESTIGOID"]) for r in read_dbf_rows(pkg_dir, "gTestigo.DBF")}
    usuperfi_uids = {int(r["UNIDADID"]) for r in read_dbf_rows(pkg_dir, "uSuperfi.DBF")}
    uinforme_uids = {int(r["UNIDADID"]) for r in read_dbf_rows(pkg_dir, "uInforme.DBF")}
    mercado_uids = {int(r["UNIDADID"]) for r in read_dbf_rows(pkg_dir, "Mercado.DBF")}
    coste_uids = {int(r["UNIDADID"]) for r in read_dbf_rows(pkg_dir, "Coste.DBF")}
    costec_uids = {int(r["UNIDADID"]) for r in read_dbf_rows(pkg_dir, "CosteC.DBF")}

    check_table_pk_and_identif("Unid.DBF", unid_rows, "UNIDADID")
    for r in unid_rows:
        uid = int(r["UNIDADID"])
        vinc = int(r["VINCULADO"])
        assert int(r["USOID"]) in usos_ids, f"Unid[{uid}].USOID={r['USOID']} no existe en Usos.DBF"
        assert int(r["GDISTRIID"]) in gdistri_ids, f"Unid[{uid}].GDISTRIID={r['GDISTRIID']} no existe en gDistri.DBF"
        assert int(r["GTESTIGOID"]) in gtestigo_ids, f"Unid[{uid}].GTESTIGOID={r['GTESTIGOID']} no existe en gTestigo.DBF"
        assert int(r["GDOCLEGID"]) in gdocleg_ids, f"Unid[{uid}].GDOCLEGID={r['GDOCLEGID']} no existe en GDocLeg.DBF"
        if vinc > 0:
            assert vinc in unid_ids, f"Unid[{uid}].VINCULADO={vinc} no existe en Unid.DBF"
        for child_name, child_set in (
            ("uSuperfi.DBF", usuperfi_uids),
            ("uInforme.DBF", uinforme_uids),
            ("Mercado.DBF", mercado_uids),
            ("Coste.DBF", coste_uids),
            ("CosteC.DBF", costec_uids),
        ):
            assert uid in child_set, f"Falta fila 1:1 para UNIDADID={uid} en {child_name}"

    rentespe_rows = read_dbf_rows(pkg_dir, "RentEspe.DBF")
    for r in rentespe_rows:
        assert int(r["UNIDADID"]) in unid_ids, f"RentEspe.UNIDADID={r['UNIDADID']} no existe en Unid.DBF"
        nf = r.get("_NullFlags") or r.get("_NULLFLAGS")
        assert not (nf and any(b != 0 for b in nf)), "RentEspe: _NullFlags no cero"
    if rentespe_rows:
        checks.append(f"RentEspe.DBF: {len(rentespe_rows)} fila(s), _NullFlags=0")

    dcargas_rows = read_dbf_rows(pkg_dir, "dCargas.DBF")
    check_table_pk_and_identif("dCargas.DBF", dcargas_rows, "DCARGAID")
    for r in dcargas_rows:
        assert int(r["GDOCLEGID"]) in gdocleg_ids, f"dCargas.GDOCLEGID={r['GDOCLEGID']} no existe en GDocLeg.DBF"

    imagenes_rows = read_dbf_rows(pkg_dir, "Imagenes.DBF")
    if imagenes_rows:
        seen_img_ids: list[int] = []
        for idx, r in enumerate(imagenes_rows, 1):
            assert int(r["IDENTIFID"]) == identif_id, f"Imagenes.DBF[{idx}]: IDENTIFID={r['IDENTIFID']} != {identif_id}"
            iid = int(r["IMAGENID"])
            assert iid >= 1, f"Imagenes.DBF[{idx}]: IMAGENID={iid} inválido"
            seen_img_ids.append(iid)
            uid_img = int(r.get("UNIDADID") or 0)
            if uid_img > 0:
                assert uid_img in unid_ids, f"Imagenes.DBF[{idx}]: UNIDADID={uid_img} no existe en Unid.DBF"
        assert len(seen_img_ids) == len(set(seen_img_ids)), f"Imagenes.DBF: IMAGENID duplicado: {seen_img_ids}"
        checks.append(f"Imagenes.DBF: {len(imagenes_rows)} fila(s), IMAGENID únicos={len(seen_img_ids)}")

    return {
        "identif_id": identif_id,
        "checks": checks,
    }


def verify_patch_diff(
    input_tas: Path,
    output_tas: Path,
    touched_tables: list[str],
    added_files: list[str] | None = None,
) -> dict[str, Any]:
    """Compare input_tas vs output_tas byte-by-byte, cell-by-cell, inserted rows, and FK integrity."""
    allowed_changed_stems = {Path(t).stem.lower() for t in touched_tables}
    expected_added = [f for f in (added_files or [])]
    ctx = CatalogContext()

    with zipfile.ZipFile(input_tas, "r") as z1, zipfile.ZipFile(output_tas, "r") as z2:
        assert z2.testzip() is None, "CRC corrupto en el .tas de salida"
        n1 = [i.filename for i in z1.infolist()]
        n2 = [i.filename for i in z2.infolist()]
        n1_set = set(n1)
        expected_n2 = n1 + [f for f in expected_added if f not in n1_set]
        assert n2 == expected_n2, f"Lista de entradas ZIP difiere: extra={set(n2) - set(expected_n2)}, faltan={set(expected_n2) - set(n2)}"
        assert all(i.compress_type == zipfile.ZIP_DEFLATED for i in z2.infolist())

        changed_files: list[str] = []
        identical_files = 0
        intocable_hashes: dict[str, str] = {}
        for name in n1:
            b1 = z1.read(name)
            b2 = z2.read(name)
            h1 = sha256_bytes(b1)
            h2 = sha256_bytes(b2)
            stem_u = Path(name).stem.upper()
            if stem_u in INTOCABLE_TABLES:
                assert h1 == h2, f"TABLA INTOCABLE ALTERADA: {name} ({h1} != {h2})"
                intocable_hashes[name] = h2
            if b1 == b2:
                identical_files += 1
            else:
                changed_files.append(name)
                stem_l = Path(name).stem.lower()
                ext_l = Path(name).suffix.lower()
                assert stem_l in allowed_changed_stems and ext_l in {".dbf", ".fpt"}, (
                    f"ARCHIVO NO AUTORIZADO MODIFICADO: {name}"
                )

        # Cell-by-cell + inserted rows dbfread comparison on all DBFs
        cell_diffs: list[dict[str, Any]] = []
        inserted_rows: list[dict[str, Any]] = []
        nullflag_violations: list[str] = []
        with tempfile.TemporaryDirectory(prefix="tas_diff_", dir=str(ROOT / "output")) as td:
            d1 = Path(td) / "orig"
            d2 = Path(td) / "patched"
            d1.mkdir()
            d2.mkdir()
            z1.extractall(d1)
            z2.extractall(d2)

            for p1 in sorted(d1.iterdir(), key=lambda x: x.name.lower()):
                if p1.suffix.lower() != ".dbf":
                    continue
                p2 = d2 / p1.name
                t1 = DBF(str(p1), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=False)
                t2 = DBF(str(p2), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=False)
                r1 = [dict(r) for r in t1]
                r2 = [dict(r) for r in t2]
                assert len(r1) == len(r2) or p1.stem.lower() in allowed_changed_stems
                if p1.stem.upper() in APPEND_ONLY_TABLES:
                    assert len(r2) >= len(r1), f"APPEND_ONLY violado en {p1.name}: filas reducidas ({len(r2)} < {len(r1)})"

                # Check existing rows
                for idx in range(min(len(r1), len(r2))):
                    nf1 = r1[idx].get("_NullFlags") or r1[idx].get("_NULLFLAGS")
                    nf2 = r2[idx].get("_NullFlags") or r2[idx].get("_NULLFLAGS")
                    if p1.stem.lower() in allowed_changed_stems:
                        if nf2 and any(b != 0 for b in nf2):
                            nullflag_violations.append(f"{p1.name} fila {idx + 1} (parcheada): _NullFlags={nf2.hex()}")
                    else:
                        assert nf1 == nf2, f"{p1.name} fila {idx + 1}: _NullFlags alterado en tabla no tocada"
                    for col in r1[idx]:
                        if col.lower() == "_nullflags":
                            continue
                        v1 = r1[idx][col]
                        v2 = r2[idx][col]
                        if v1 != v2:
                            if p1.stem.upper() in APPEND_ONLY_TABLES:
                                raise AssertionError(
                                    f"APPEND_ONLY violado en {p1.name} fila {idx + 1} col {col}: {v1!r} -> {v2!r}"
                                )
                            cell_diffs.append(
                                {
                                    "table": p1.name,
                                    "row": idx + 1,
                                    "column": col,
                                    "old_value": v1,
                                    "new_value": v2,
                                }
                            )

                # Check newly inserted rows
                for idx in range(len(r1), len(r2)):
                    nf2 = r2[idx].get("_NullFlags") or r2[idx].get("_NULLFLAGS")
                    if nf2 and any(b != 0 for b in nf2):
                        nullflag_violations.append(f"{p1.name} fila {idx + 1} (insertada): _NullFlags={nf2.hex()}")
                    if p1.stem.upper() == "IMAGENES":
                        im_val = str(r2[idx].get("IMAGEN") or "")
                        base = Path(im_val.replace("\\", "/")).name
                        fp_added = d2 / base
                        assert fp_added.is_file(), f"Adjunto insertado en Imagenes.DBF falta en el ZIP: {base}"
                        expected_mb = round(fp_added.stat().st_size / 1_000_000.0, 2)
                        actual_mb = round(float(r2[idx].get("TAMANO") or 0.0), 2)
                        assert actual_mb == expected_mb, (
                            f"TAMANO no coincide para {base}: DBF={actual_mb} != real={expected_mb}"
                        )
                    non_empty = {
                        k: v
                        for k, v in r2[idx].items()
                        if k.lower() != "_nullflags" and v not in ("", 0, 0.0, False, None, b"")
                    }
                    inserted_rows.append(
                        {
                            "table": p1.name,
                            "row": idx + 1,
                            "values": non_empty,
                        }
                    )

            integrity = verify_key_integrity(d2, ctx)

        assert not nullflag_violations, f"Se detectaron bits NULL en _NullFlags: {nullflag_violations}"

    return {
        "total_zip_entries": len(n2),
        "orig_zip_entries": len(n1),
        "added_files": expected_added,
        "byte_identical_files": identical_files,
        "changed_files": changed_files,
        "intocable_hashes": intocable_hashes,
        "cell_diffs": cell_diffs,
        "inserted_rows": inserted_rows,
        "key_integrity": integrity,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Parchea un .tas existente (UPDATE e INSERT) sin alterar archivos INTOCABLE.")
    parser.add_argument("--input-tas", type=Path, default=DEFAULT_INPUT_TAS)
    parser.add_argument("--patch-json", type=Path, default=None, help="Ruta a JSON de parche (si se omite, usa --preset)")
    parser.add_argument(
        "--preset",
        choices=["3cell", "insert_demo"],
        default="3cell",
        help="Parche integrado cuando no se pasa --patch-json (default: 3cell)",
    )
    parser.add_argument("--output-tas", type=Path, default=DEFAULT_OUTPUT_TAS)
    parser.add_argument("--nuevo-nnro", type=str, default=None, help="Opcional: nuevo NNRO de 6 dígitos para importar como copia sin colisión")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.patch_json is not None:
        patch_spec = json.loads(args.patch_json.read_text(encoding="utf-8"))
    elif args.preset == "insert_demo":
        patch_spec = build_insert_validation_patch()
    else:
        patch_spec = build_default_3cell_patch()

    summary = patch_tas(args.input_tas, patch_spec, args.output_tas, nuevo_nnro=args.nuevo_nnro)
    diff = verify_patch_diff(
        args.input_tas,
        args.output_tas,
        summary["touched_tables"],
        added_files=summary.get("added_files"),
    )

    print(f"[OK] Parche aplicado: {args.input_tas.name} -> {args.output_tas.as_posix()}")
    if summary["nuevo_nnro"]:
        print(f"     Renumeración NNRO: {summary['nuevo_nnro']}")
    print(
        f"[PASS] Integridad ZIP + SHA-256: {diff['byte_identical_files']}/{diff['total_zip_entries']} archivos 100% idénticos byte a byte."
    )
    print(f"       Tablas INTOCABLE verificadas ({len(diff['intocable_hashes'])} ficheros .dbf/.fpt): 100% SHA-256 idéntico.")
    print(f"       Archivos modificados ({len(diff['changed_files'])}): {', '.join(diff['changed_files'])}")
    print(
        f"[PASS] Verificación dbfread: {len(diff['cell_diffs'])} celda(s) actualizadas, "
        f"{len(diff['inserted_rows'])} fila(s) insertadas, 0 bits NULL en _NullFlags."
    )
    for cd in diff["cell_diffs"]:
        print(f"  [UPD] {cd['table']} (fila {cd['row']}) | {cd['column']}: {cd['old_value']!r} -> {cd['new_value']!r}")
    for ins in diff["inserted_rows"]:
        print(f"  [INS] {ins['table']} (fila {ins['row']}): {ins['values']}")
    print("[PASS] Integridad referencial y catálogos verificados:")
    for chk in diff["key_integrity"]["checks"]:
        print(f"  - {chk}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
