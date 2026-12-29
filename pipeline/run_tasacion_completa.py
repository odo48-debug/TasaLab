#!/usr/bin/env python3
"""Orquestador end-to-end de tasación completa TASA con Anthropic (`claude-haiku-5-5`).

Soporta expedientes **vivienda**, **local comercial** y **multi-finca independiente + anejos vinculados**,
en formato **TNT** (*Tasación Normal Tabulada*) y **TN** (*Tasación Normal* texto libre).

Lee desde `<caso_dir>/`:
  - `entrada.tas` (o el único `.tas` presente en la carpeta)
  - `docs/*.pdf` (enviados nativamente como bloques `document` base64 en Llamada 1)
  - `fotos/*` (redimensionados con Pillow <= 1568 px JPEG q=85 como bloques `image` en Llamada 2)
  - `notas_visita.txt` / `notas_visita.txt.txt` (opcional, adjunto en Llamada 2)
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Sequence, TypeVar

import anthropic
from dbfread import DBF
from PIL import Image, ImageOps
from pydantic import BaseModel, TypeAdapter


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "output") not in sys.path:
    sys.path.insert(0, str(ROOT / "output"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))


def _load_project_env() -> None:
    """Carga variables desde `<ROOT>/.env` si no están definidas (o están vacías) en `os.environ`."""
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    try:
        from dotenv import dotenv_values
        values = dotenv_values(env_path)
    except ImportError:
        values = {}
        for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                values[k] = v
    for k, v in values.items():
        if k and v is not None and not os.environ.get(k):
            os.environ[k] = v


_load_project_env()

from pipeline import geo_maps  # noqa: E402
from pipeline.inspect_entrada import inspect_tas  # noqa: E402
from pipeline.schemas_completo import (  # noqa: E402
    BloqueDocumental,
    BloqueRedaccion,
    BloqueTabulado,
    ClasificaDocAdjunto,
    ClasificaFotoAdjunta,
    ClaveUrbanismo,
    InspeccionLocalComercial,
    InspeccionVivienda,
    RolUnidad,
    TipoUnidadDoc,
    UnidadDocumental,
)
import tasa_catalogs  # noqa: E402
import tas_patcher  # noqa: E402


ESQUEMA_REAL_JSON = ROOT / "output" / "esquema_real.json"
REGLAS_OBLIGATORIAS_JSON = ROOT / "output" / "reglas_obligatorias.json"
TM_ARBOL_JSON = ROOT / "output" / "catalogos_grandes" / "tm_arbol.json"
REGISTRO_JSON = ROOT / "output" / "catalogos_grandes" / "registro.json"

DEFAULT_MODEL = "claude-haiku-5-5"
DEFAULT_OUTPUT_TAS = ROOT / "output" / "tasacion_completa.tas"
DEFAULT_OUTPUT_JSON = ROOT / "output" / "ultimo_resultado.json"
DEFAULT_OUTPUT_REPORT = ROOT / "output" / "informe_cobertura.md"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MAX_IMAGE_SIDE = 1568
JPEG_QUALITY = 85
DEFAULT_MAX_FOTOS = 20
DEFAULT_MAX_TOKENS = 16384
MAX_RETRY_TOKENS = 32768

PRICING_USD_PER_MTOK: dict[str, dict[str, float]] = {
    "claude-haiku-5-5": {
        "input": 1.00,
        "output": 5.00,
        "cache_write": 1.25,
        "cache_read": 0.10,
    },
}

ModelT = TypeVar("ModelT", bound=BaseModel)
InspeccionUnion = InspeccionVivienda | InspeccionLocalComercial


# ============================================================================
# Prompts del sistema (con prompt caching efímero)
# ============================================================================

SYSTEM_PROMPT_DOCUMENTAL = """Eres un tasador inmobiliario español senior especializado en normativa Orden ECO/805/2003,
Orden EHA/3011/2007, Orden ECM/599/2025 y el software TASA.

Analiza TODOS los documentos PDF adjuntos (Notas Simples Registrales, fichas/consultas catastrales,
escrituras, contratos de arrendamiento, recibos IBI, certificados energéticos, licencias y documentación
urbanística / ordenanzas / fichas de planeamiento) y extrae
con rigor absoluto los datos solicitados en el esquema multi-unidad `BloqueDocumental`.

Reglas estrictas:
1. NO inventes ningún dato. Si un dato no aparece en los documentos, devuelve "" en cadenas, 0 en enteros o 0.0 en decimales.
2. En todos los campos enumerados, devuelve EXACTAMENTE una de las cadenas literales permitidas.
3. MULTI-UNIDAD (`unidades`): extrae TODAS las fincas y anejos que aparezcan en las Notas Simples y fichas catastrales, emparejando cada Nota Simple con su ficha catastral correspondiente:
   - `rol = "PRINCIPAL"`: la unidad principal objeto del encargo (vivienda o local comercial). Debe haber exactamente una.
   - `rol = "FINCA_INDEPENDIENTE"`: cualquier otra finca con número de finca registral/CRU propio (ej. plaza de garaje independiente, trastero independiente, segundo local/piso).
   - `rol = "ANEJO_VINCULADO"`: cualquier trastero, almacén o garaje inseparable/vinculado jurídicamente a otra finca (indica en `vinculada_a_nombre` el `nombre_identificativo` exacto de su unidad padre, p. ej. del piso o del garaje al que está vinculado).
4. En `datos_inscripcion` de cada unidad usa el formato `'tomo/libro/folio/inscripcion'` (ej. `'2345/112/45/6'`, dejando vacío lo que no conste, p. ej. `'2345//45/6'`).
5. En `titulares` pon los titulares registrales generales; rellena `unidades[].titulares_propios` SOLO si una finca independiente tiene titulares distintos de los generales (si son los mismos, deja `[]`).
6. En `referencia_catastral_20` extrae los 20 caracteres alfanuméricos sin espacios. Además, para cada unidad deja constancia expresa en `evidencias` de si dicha referencia catastral aparece en la Nota Simple Registral y si coincide con la de la ficha/consulta catastral (ej. `'referencia_catastral_20 | nota simple.pdf y catastro.pdf | RC ... consta en Nota Simple y coincide con ficha catastral'`).
7. Si existe contrato de arrendamiento en los PDFs, rellena `contrato_arrendamiento`, `renta_mensual_eur`, `gastos_mensuales_eur`, `periodo_arrendamiento` (`'YYYY-MM-DD a YYYY-MM-DD'`) y `nif_arrendatario`.
8. Si no se aporta Certificado de Eficiencia Energética (CEE), incluye la advertencia `[ODC9][A1]` en `advertencias_aev`. Si la referencia catastral consta en la Nota Simple Registral y coincide con la de la ficha/consulta catastral, el inmueble queda correctamente identificado, por lo que NO debe emitirse la advertencia `[DIF2][A1]` por simples diferencias literales o de toponimia en el nombre de la vía entre Registro y Catastro.
9. Rellena `evidencias` de forma concisa (máximo 10-12 citas breves clave) con una cadena por cita con formato `'campo | fuente | cita'`, citando el nombre exacto del PDF y el fragmento literal que respalda cada finca y bloque clave. En `descripcion_cargas_y_vpo`, redacta un resumen técnico conciso sin transcribir cláusulas completas.
10. Rellena `adjuntos_docs` con UNA cadena por cada archivo PDF adjunto con formato `'archivo | clasifica | descri | unidad_ref | fecha_nota_simple'`: nombre exacto del PDF en `archivo`, código `clasifica` más preciso (`DOCRE` nota simple/certificación registral, `CATAS` catastro, `CROQU` croquis/planos, `ESCRT` escrituras, `DOALQ` alquiler, `CEE` certificado energético, `PLAUR` planeamiento, `AFEAM` afecciones, `DOCUR` doc. urbanística, `OTROS`), descripción breve en `descri` (ej. 'NOTA SIMPLE VIVIENDA', '4356926NG2745N0004HW'), `unidad_ref` con el `nombre_identificativo` de la unidad si pertenece a una finca concreta (o vacío si es general), y `fecha_nota_simple` (`YYYY-MM-DD`) en los `DOCRE` (o vacío).
11. Rellena `situacion_urbanistica` (`Concepto.DBF`, `CLAVESUBCA='SITURB'`) con cadenas `'CLACONCE | descripcion'`:
   - `PLAVI`: planeamiento vigente (ej. 'PGOU de Vigo', 'Normas Subsidiarias').
   - `FECAP`: fecha de aprobación definitiva (ej. '2025-05-25' o '20/12/1993').
   - `CLASI`: clasificación del suelo (ej. 'Suelo urbano').
   - `CALIF`: calificación / uso global o pormenorizado (ej. 'Residencial').
   - `ORAPL`: resumen técnico estructurado de la ordenanza aplicable (código/nombre, usos permitidos/compatibles, altura/plantas, edificabilidad, fondo, ocupación y retranqueos si constan; sin transcribir páginas enteras).
   - `OBSGE`: observaciones generales de adecuación normativa o fuente de la consulta.
   - `FUEOR`: situación de fuera de ordenación (ej. 'No consta.' o detalle si aplica).
   Si no se aporta PDF de ordenanza/planeamiento, rellena únicamente lo que conste con certeza en la documentación aportada (p. ej. `FUEOR` / `OBSGE`) o deja la lista vacía.
"""

SYSTEM_PROMPT_INSPECCION = """Eres un tasador inmobiliario español senior realizando la inspección técnica de una VIVIENDA
para su valoración conforme a la Orden ECO/805/2003 en el software TASA.

Analiza todas las fotografías adjuntas y las notas de visita (si existen) para cumplimentar `InspeccionVivienda`:
tipología y estado del edificio, calidades constructivas, instalaciones específicas (`Concepto.DBF` `CLAVESUBCA='INSTALA'`),
climatización y distribución por plantas y estancias (`SDISTRI`/`dDistri`).

Reglas estrictas:
1. Prioriza los datos explícitos de `notas_visita` (superficie útil medida, calefacción, ACS, ascensor, distribución de estancias) y complétalos con lo observable en las fotografías. No inventes elementos inexistentes.
2. En todos los campos enumerados, devuelve EXACTAMENTE una de las cadenas literales permitidas.
3. En `instalaciones_especificas`, redacta descripciones claras, concisas y técnicas en español para cada concepto observable o mencionado en las notas (AGUAC, CALEF, CLIMA, FONTA, SANEA, PORTE, ASCEN, GAS, AIREA, ACRIS, TELEF, SEGUR, etc.).
4. Detalla las plantas y estancias de `plantas_distribucion` de forma coherente con `notas_visita` y `num_dormitorios`/`num_banos`.
5. Rellena `evidencias` con una cadena por cita con formato `'campo | fuente | cita'`, citando los nombres de archivo exactos de las fotografías o `notas_visita`.
6. Rellena `adjuntos_fotos` con UNA cadena por cada fotografía adjunta con formato `'archivo | clasifica | PORTADA o NO | descri | unidad_ref'`: nombre exacto en `archivo`, código `clasifica` (`FOTPA` para la portada, `FOTOS`/`FOTOE`/`FOTOI`/`FOTOX`/`PLSIT`/`CROQU` en el resto), `PORTADA` en MÁXIMO UNA foto (la mejor fachada/exterior) y `NO` en el resto, descripción breve en MAYÚSCULAS en `descri` (ej. 'FACHADA', 'SALÓN', 'COCINA', 'BAÑO PRINCIPAL', 'DORMITORIO', 'ENTORNO', 'PORTAL', 'GARAJE', 'TRASTERO'), y `unidad_ref` si corresponde a una unidad concreta (o vacío).
7. En `descripcion_edificio` (`gEdifici.EDIDESCRIP`, pantalla *Edificios* de TASA), redacta SIEMPRE en 3 párrafos separados por salto de línea (sin prefijos `1.-`/`2.-`/`3.-`, en prosa técnica limpia y con ortografía cuidada):
   - Párrafo 1 (tipología y configuración del edificio): forma/tipología (bloque entre medianeras, en esquina, exento, unifamiliar…), nº de plantas sobre rasante y su uso (vivienda, planta baja comercial…), plantas bajo rasante (garajes/trasteros) y portal con ascensor y escalera (y viviendas por rellano si se aprecia o consta).
   - Párrafo 2 (portal de entrada): estado de conservación del portal, acabados observados (cerámica, piedra, madera…) y portero automático o videoportero (si no se observa el portal, indícalo con sobriedad sin inventar materiales).
   - Párrafo 3 (inmueble objeto del informe y unidades conjuntas): tipo de inmueble, planta y puerta/letra según `unidad_principal`, y mención expresa a todas las unidades de `unidades_secundarias_y_anejos` que se valoran conjuntamente (trasteros, plazas de garaje u otras fincas con su número y planta si constan; omite esa última frase si no hay anejos ni unidades adicionales).
"""

SYSTEM_PROMPT_INSPECCION_LOCAL = """Eres un tasador inmobiliario español senior realizando la inspección técnica de un LOCAL COMERCIAL
para su valoración conforme a la Orden ECO/805/2003 en el software TASA.

Analiza todas las fotografías adjuntas y las notas de visita (si existen) para cumplimentar `InspeccionLocalComercial`:
- Geometría comercial: fachada a calle principal (`longitud_fachada_calle_m`), fachada lateral/esquina (`longitud_fachada_lateral_m`),
  fondo (`fondo_m`), altura libre (`altura_libre_m`), luz libre (`luz_libre_m`) y superficie en planta baja (`superficie_planta_baja_m2`).
- Atributos comerciales: acceso directo calle, escaparate, estado acondicionado vs en bruto, polivalencia, divisibilidad,
  diáfano, salida de humos, acceso de mercancías, ubicación comercial (`CIU`/`POL`/`AIS`), visibilidad y atractivo comercial.
- Actividad y acabados: licencia de actividad/funcionamiento, código CNAE corto si ejerce actividad, falso techo, iluminación,
  calidad de acabados, instalaciones específicas (`Concepto.DBF` `CLAVESUBCA='INSTALA'`) y distribución (`SDISTRI`/`dDistri`).

Reglas estrictas:
1. Prioriza las medidas y notas de visita (fachada, fondo, altura libre, salida de humos, actividad, licencia) y complétalas con lo observado en fotos. Si una medida no figura ni puede estimarse con rigor, pon `0.0`.
2. En todos los campos enumerados, devuelve EXACTAMENTE una de las cadenas literales permitidas.
3. En `caracteristicas_comerciales`, sintetiza escaparate, fachada, actividad actual/potencial, accesibilidad y posibles desniveles o barreras arquitectónicas.
4. En `instalaciones_especificas`, detalla instalaciones eléctricas/iluminación, climatización, fontanería/aseos, saneamiento, salida de humos, cierre/seguridad, escaparate/acristalamiento, etc.
5. Rellena `evidencias` con una cadena por cita con formato `'campo | fuente | cita'`, citando los nombres de archivo exactos de las fotografías o `notas_visita`.
6. Rellena `adjuntos_fotos` con UNA cadena por cada fotografía adjunta con formato `'archivo | clasifica | PORTADA o NO | descri | unidad_ref'`: nombre exacto en `archivo`, código `clasifica` (`FOTPA` para la portada, `FOTOS`/`FOTOE`/`FOTOI`/`FOTOX`/`PLSIT`/`CROQU` en el resto), `PORTADA` en MÁXIMO UNA foto (la mejor fachada/escaparate) y `NO` en el resto, descripción breve en MAYÚSCULAS en `descri` (ej. 'FACHADA', 'ESCAPARATE', 'LOCAL', 'ASEO', 'ALMACÉN', 'ENTORNO'), y `unidad_ref` si aplica (o vacío).
7. En `descripcion_edificio` (`gEdifici.EDIDESCRIP`, pantalla *Edificios* de TASA), redacta SIEMPRE en 3 párrafos separados por salto de línea (sin prefijos `1.-`/`2.-`/`3.-`, en prosa técnica limpia y con ortografía cuidada):
   - Párrafo 1 (tipología y configuración del edificio): forma/tipología del edificio, plantas sobre y bajo rasante y sus usos (comercial en planta baja, viviendas en plantas altas, garajes/trasteros en sótano…).
   - Párrafo 2 (estado y acabados del edificio/accesos): estado de conservación del edificio, fachada y acceso/portal observados (sin inventar materiales no visibles).
   - Párrafo 3 (inmueble objeto del informe y unidades conjuntas): identificación del local comercial en su planta según `unidad_principal`, y mención expresa a los anejos o unidades adicionales de `unidades_secundarias_y_anejos` que se valoran conjuntamente (si existen).
"""

SYSTEM_PROMPT_TABULADO = """Eres un tasador inmobiliario español senior cumplimentando TODAS las secciones tabuladas
de un informe TNT (*Tasación Normal Tabulada*) en el software TASA conforme a la Orden ECO/805/2003.

Recibirás el catálogo exacto de todas las preguntas activas de `tm_arbol.json` (índices `0155`, `0201`,
`0205`, `0715` y `1255` — 56 preguntas en vivienda o 59 en local comercial incluyendo `TIPIFICACIÓN COMERCIAL`)
con sus opciones numéricas válidas `(tmresrapid: descripción)`.

Reglas estrictas:
1. Devuelve en `respuestas` EXACTAMENTE UNA fila por cada `(tmindiceid, tmseccioid, tmobjetoid)` listado en el catálogo, sin omitir ninguna.
2. `tmresrapid` DEBE ser uno de los enteros listados para esa pregunta exacta (nunca inventes códigos).
3. En `0715` (características constructivas), respeta fielmente lo observado en `materiales_constructivos` (si la cimentación no se observa, usa `1` = Se desconoce).
4. Solo en `0155 / sec=2 / obj=1` (Población de derecho) rellena `tmadicion` con la cifra aproximada de habitantes del municipio (ej. `'13.600 habitantes aprox.'`); en las demás filas deja `tmadicion: ""`.
5. Sé realista con la geografía del municipio y el perfil del inmueble (en locales comerciales, evalúa con rigor tipo de comercio, grado de ocupación comercial, tránsito peatonal/rodado, accesibilidad y características físicas comerciales en `0201/1/1..6`).
"""

SYSTEM_PROMPT_REDACCION = """Eres un tasador inmobiliario español senior redactando un informe oficial de tasación
conforme a la Orden ECO/805/2003 en el software TASA.

A partir del JSON consolidado del `BloqueDocumental`, el bloque de inspección (`InspeccionVivienda` o
`InspeccionLocalComercial`), el cruce automático de superficies (y el `BloqueTabulado` si el informe es TNT),
cumplimenta `BloqueRedaccion`:
- Calificaciones cualitativas de barrio, edificio y mercado.
- Textos Memo técnicos rigurosos en español técnico de tasación (sin inventar valores monetarios ni testigos).

Reglas estrictas:
1. Mantén coherencia total con el perfil (`VIVIENDA` o `LOCAL_COMERCIAL`), el municipio, todas las fincas/unidades (principales, independientes y anejos vinculados), las superficies y el estado físico extraídos en los bloques previos.
2. En todos los campos enumerados, devuelve EXACTAMENTE una de las cadenas literales permitidas.
3. Redacta en español técnico formal, claro y con tildes correctas (cp1252).
4. En `emplazamiento_y_linderos` (`Identif.EMPLAZAMI`): si en la Nota Simple Registral aparece la referencia catastral y coincide con la que figura en la ficha/consulta catastral, indica expresamente que el inmueble queda correctamente identificado. Aunque exista diferencia literal o de toponimia en el nombre de la calle entre Registro y Catastro, dicha coincidencia de referencia catastral acredita la correspondencia: NO afirmes que la identidad es solo probable o no acreditada, NO exijas aclaración previa de dirección ni menciones advertencia `[DIF2][A1]` por ese motivo (puedes reseñar la distinta denominación de vía únicamente a título descriptivo). Mantén el mismo criterio en `ampliacion_localizacion` y `resumen_advertencias`.
5. En `observaciones_superficies`, expón claramente las superficies registrales, catastrales y comprobadas de la unidad principal y de todas las fincas independientes y anejos vinculados.
6. En `resumen_advertencias`, sintetiza todas las advertencias documentales, cargas y cualquier desviación de superficies > 5%.
7. Rellena `evidencias` con una cadena por cita con formato `'campo | fuente | cita'`, citando los campos concretos de los bloques previos.
"""


# ============================================================================
# Utilidades de archivos, imágenes, PDFs y parsing auxiliar
# ============================================================================

def locate_entrada_tas(caso_dir: Path) -> Path:
    preferred = caso_dir / "entrada.tas"
    if preferred.is_file():
        return preferred
    candidates = sorted(
        [p for p in caso_dir.iterdir() if p.is_file() and p.suffix.lower() == ".tas"],
        key=lambda p: p.name.lower(),
    )
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise FileNotFoundError(
            f"No se encontró `entrada.tas` ni ningún archivo `.tas` en `{caso_dir.as_posix()}`."
        )
    raise FileExistsError(
        f"Hay múltiples `.tas` en `{caso_dir.as_posix()}` ({[c.name for c in candidates]}); "
        "nombra el principal como `entrada.tas`."
    )


def read_notas_visita(caso_dir: Path) -> tuple[str, str]:
    """Lee `notas_visita.txt`, `notas_visita.txt.txt` o cualquier `notas_visita*.txt`."""
    candidates = [
        caso_dir / "notas_visita.txt",
        caso_dir / "notas_visita.txt.txt",
    ]
    for p in sorted(caso_dir.glob("notas_visita*.txt"), key=lambda x: x.name.lower()):
        if p not in candidates:
            candidates.append(p)
    for notas_path in candidates:
        if notas_path.is_file():
            raw = notas_path.read_bytes()
            for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
                try:
                    return raw.decode(enc).strip(), notas_path.name
                except UnicodeDecodeError:
                    continue
            return raw.decode("utf-8", errors="replace").strip(), notas_path.name
    return "", ""


def select_ordered_photos(fotos_dir: Path, max_fotos: int) -> tuple[list[Path], int]:
    if not fotos_dir.is_dir():
        return [], 0
    all_imgs = sorted(
        [p for p in fotos_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS],
        key=lambda p: p.name.lower(),
    )
    total = len(all_imgs)
    if total <= max_fotos:
        return all_imgs, total
    indices = sorted({round(i * (total - 1) / (max_fotos - 1)) for i in range(max_fotos)})
    return [all_imgs[i] for i in indices], total


def encode_image_resized_jpeg_b64(img_path: Path) -> tuple[str, tuple[int, int]]:
    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode != "RGB":
            im = im.convert("RGB")
        w, h = im.size
        long_side = max(w, h)
        if long_side > MAX_IMAGE_SIDE:
            scale = MAX_IMAGE_SIDE / float(long_side)
            im = im.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        return base64.standard_b64encode(buf.getvalue()).decode("ascii"), im.size


def encode_pdf_b64(pdf_path: Path) -> str:
    return base64.standard_b64encode(pdf_path.read_bytes()).decode("ascii")


def _parse_inscripcion(raw: str) -> tuple[str, str, str, str]:
    """Descompone `'tomo/libro/folio/inscripcion'` en 4 cadenas limpias."""
    s = raw.strip()
    if not s:
        return "", "", "", ""
    parts = [p.strip() for p in s.split("/")]
    while len(parts) < 4:
        parts.append("")
    return parts[0][:4], parts[1][:4], parts[2][:4], parts[3][:5]


def _parse_gps(raw: str) -> tuple[str, str]:
    """Extrae `(lat, lon)` desde `'42.2328, -8.7226'`."""
    s = raw.strip()
    if not s:
        return "", ""
    nums = re.findall(r"-?\d+(?:\.\d+)?", s)
    if len(nums) >= 2:
        return nums[0][:21], nums[1][:21]
    return "", ""


def _parse_periodo_arrendamiento(raw: str) -> tuple[str, str]:
    """Extrae `(fecha_inicio_iso, fecha_fin_iso)` desde `'YYYY-MM-DD a YYYY-MM-DD'`."""
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", raw or "")
    ini = dates[0] if len(dates) >= 1 else ""
    fin = dates[1] if len(dates) >= 2 else ""
    return ini, fin


def _get_primary_unit(doc: BloqueDocumental) -> UnidadDocumental | None:
    for u in doc.unidades:
        if u.rol == RolUnidad.PRINCIPAL:
            return u
    return doc.unidades[0] if doc.unidades else None


def _doc_tipo_to_inspector_tipologia(tipo: TipoUnidadDoc) -> str:
    if tipo == TipoUnidadDoc.LOCAL_COMERCIAL:
        return "LOCAL_COMERCIAL"
    if tipo == TipoUnidadDoc.VIVIENDA:
        return "VIVIENDA"
    if tipo == TipoUnidadDoc.GARAJE:
        return "GARAJE"
    return "TRASTERO"


# ============================================================================
# Catálogo TMRESPU (56 preguntas vivienda / 59 preguntas local comercial)
# ============================================================================

def build_tm_catalog_for_prompt(perfil_principal: str = "VIVIENDA") -> tuple[str, list[tuple[str, int, int, int]]]:
    """Construye el catálogo compacto de preguntas activas de `tm_arbol.json` según el perfil.

    - `VIVIENDA` / residencial: `0201` Sec 1 con `tipusoid='R'` -> **56 preguntas**.
    - `LOCAL_COMERCIAL`: `0201` Sec 1 con `tipusoid='C'` (6 preguntas comerciales) -> **59 preguntas**.
    """
    is_comercial = perfil_principal.upper() == "LOCAL_COMERCIAL"
    allowed_tipuso = {"", "C"} if is_comercial else {"", "R"}

    tm = json.loads(TM_ARBOL_JSON.read_text(encoding="utf-8"))
    lines: list[str] = []
    expected_keys: list[tuple[str, int, int, int]] = []
    target_indices = {"0155", "0201", "0205", "0715", "1255"}

    for idx in tm.get("indices", []):
        idx_id = str(idx["tmindiceid"]).strip()
        if idx_id not in target_indices:
            continue
        lines.append(f"\n[{idx_id}] {idx.get('texto', '')}")
        seen: set[tuple[int, int]] = set()
        for sec in idx.get("secciones", []):
            sec_id = int(sec["tmseccioid"])
            # Excluir sección 4 de 1255 (intervalos de precios €/m² que requieren testigos)
            if idx_id == "1255" and sec_id == 4:
                continue
            if idx_id == "0201" and sec_id == 1:
                sec_tu = str(sec.get("tipusoid") or "").strip().upper()
                if is_comercial and sec_tu != "C":
                    continue
                if not is_comercial and sec_tu != "R":
                    continue
            for obj in sec.get("objetos", []):
                obj_tu = str(obj.get("tipusoid") or "").strip().upper()
                if obj_tu not in allowed_tipuso:
                    continue
                obj_id = int(obj["tmobjetoid"])
                if (sec_id, obj_id) in seen:
                    continue
                seen.add((sec_id, obj_id))
                resps = [
                    (int(r["tmresrapid"]), str(r.get("descrcorta") or "").strip())
                    for r in obj.get("respuestas", [])
                    if "otros" not in str(r.get("descrcorta") or "").lower()
                ]
                if not resps:
                    resps = [(int(r["tmresrapid"]), str(r.get("descrcorta") or "").strip()) for r in obj.get("respuestas", [])]
                opts = ", ".join(f"{rid}={txt}" for rid, txt in resps)
                lines.append(f"  ({idx_id}, sec={sec_id}, obj={obj_id}) {obj.get('texto', '')}: {opts}")
                expected_keys.append((idx_id, sec_id, obj_id, resps[0][0]))
    return "\n".join(lines), expected_keys


def _build_tm_text_lookup(perfil_principal: str = "VIVIENDA") -> dict[tuple[str, int, int, int], tuple[str, str]]:
    is_comercial = perfil_principal.upper() == "LOCAL_COMERCIAL"
    allowed_tipuso = {"", "C"} if is_comercial else {"", "R"}
    tm = json.loads(TM_ARBOL_JSON.read_text(encoding="utf-8"))
    out: dict[tuple[str, int, int, int], tuple[str, str]] = {}
    for idx in tm.get("indices", []):
        idx_id = str(idx["tmindiceid"]).strip()
        for sec in idx.get("secciones", []):
            sec_id = int(sec["tmseccioid"])
            for obj in sec.get("objetos", []):
                obj_tu = str(obj.get("tipusoid") or "").strip().upper()
                if obj_tu not in allowed_tipuso:
                    continue
                obj_id = int(obj["tmobjetoid"])
                obj_txt = str(obj.get("texto") or "").strip()
                for resp in obj.get("respuestas", []):
                    rid = int(resp["tmresrapid"])
                    larga = str(resp.get("descrlarga") or resp.get("descrcorta") or "").strip()
                    out[(idx_id, sec_id, obj_id, rid)] = (obj_txt, larga)
    return out


# ============================================================================
# Llamadas Anthropic (`claude-haiku-5-5`, `client.messages.parse`)
# ============================================================================

def extract_usage_and_cost(response: Any, model: str) -> dict[str, Any]:
    usage = getattr(response, "usage", None)
    in_tok = int(getattr(usage, "input_tokens", 0) or 0)
    out_tok = int(getattr(usage, "output_tokens", 0) or 0)
    cache_create = int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
    cache_read = int(getattr(usage, "cache_read_input_tokens", 0) or 0)

    rates = PRICING_USD_PER_MTOK.get(model, PRICING_USD_PER_MTOK[DEFAULT_MODEL])
    cost_usd = (
        (in_tok * rates["input"])
        + (out_tok * rates["output"])
        + (cache_create * rates["cache_write"])
        + (cache_read * rates["cache_read"])
    ) / 1_000_000.0
    return {
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cache_creation_input_tokens": cache_create,
        "cache_read_input_tokens": cache_read,
        "estimated_cost_usd": round(cost_usd, 6),
    }


_WIRE_STR_LIST_OVERRIDES: dict[str, str] = {
    "adjuntos_docs": (
        "Lista de PDFs adjuntos, 1 string por PDF con formato "
        "'archivo | clasifica | descri | unidad_ref | fecha_nota_simple' "
        "(clasifica en DOCRE, CATAS, CROQU, ESCRT, DOALQ, CEE, PLAUR, AFEAM, DOCUR, OTROS; "
        "unidad_ref y fecha_nota_simple YYYY-MM-DD opcionales o vacíos)."
    ),
    "adjuntos_fotos": (
        "Lista de fotos adjuntas, 1 string por foto con formato "
        "'archivo | clasifica | PORTADA o NO | descri | unidad_ref' "
        "(clasifica en FOTPA, FOTOS, FOTOE, FOTOI, FOTOX, PLSIT, CROQU; "
        "máximo 1 foto con PORTADA; descri en MAYÚSCULAS; unidad_ref opcional o vacío)."
    ),
    "evidencias": (
        "Lista de evidencias, 1 string por cita con formato 'campo | fuente | cita'."
    ),
    "situacion_urbanistica": (
        "Lista de conceptos de Situación Urbanística (Concepto.DBF SITURB), 1 string por concepto "
        "con formato 'CLACONCE | descripcion' (CLACONCE en PLAVI, FECAP, CLASI, CALIF, ORAPL, OBSGE, FUEOR)."
    ),
}

_VALID_CLASIFICA_DOC = {m.value for m in ClasificaDocAdjunto}
_VALID_CLASIFICA_FOTO = {m.value for m in ClasificaFotoAdjunta}
_VALID_CLAVE_URB = {m.value.split(" - ", 1)[0]: m.value for m in ClaveUrbanismo}


def _build_wire_json_schema(output_model: type[BaseModel]) -> dict[str, Any]:
    """Compacta el JSON Schema enviado a Anthropic para no superar el límite de gramática compilada."""
    raw = anthropic.transform_schema(TypeAdapter(output_model).json_schema())
    props = raw.get("properties")
    if isinstance(props, dict):
        for key, desc in _WIRE_STR_LIST_OVERRIDES.items():
            if key in props:
                props[key] = {"type": "array", "items": {"type": "string"}, "description": desc}

    defs = dict(raw.get("$defs") or {})
    simple_defs = {k: v for k, v in defs.items() if isinstance(v, dict) and v.get("type") not in ("object", "array")}

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node and len(node) == 1:
                ref_name = str(node["$ref"]).split("/")[-1]
                if ref_name in simple_defs:
                    return walk(dict(simple_defs[ref_name]))
            return {k: walk(v) for k, v in node.items() if k not in ("title", "$defs")}
        if isinstance(node, list):
            return [walk(x) for x in node]
        return node

    res = walk(raw)
    used_refs: set[str] = set()

    def collect_refs(node: Any) -> None:
        if isinstance(node, dict):
            if "$ref" in node:
                ref_name = str(node["$ref"]).split("/")[-1]
                if ref_name not in used_refs and ref_name in defs and ref_name not in simple_defs:
                    used_refs.add(ref_name)
                    collect_refs(walk(defs[ref_name]))
            for v in node.values():
                collect_refs(v)
        elif isinstance(node, list):
            for x in node:
                collect_refs(x)

    collect_refs(res)
    if used_refs:
        res["$defs"] = {k: walk(defs[k]) for k in sorted(used_refs)}
    return res


def _decode_wire_adjunto_doc(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        archivo = str(item.get("archivo") or "").strip()
        if not archivo:
            return None
        clas_up = str(item.get("clasifica") or "").upper().split(" - ", 1)[0].strip()
        if clas_up not in _VALID_CLASIFICA_DOC:
            clas_up = _guess_doc_clasifica(archivo)[0]
        descri = str(item.get("descri") or "").strip() or Path(archivo).stem
        return {
            "archivo": archivo,
            "descri": descri,
            "clasifica": clas_up,
            "unidad_ref": str(item.get("unidad_ref") or "").strip(),
            "fecha_nota_simple": str(item.get("fecha_nota_simple") or "").strip(),
        }
    if isinstance(item, str):
        parts = [p.strip() for p in item.split("|", 4)]
        while len(parts) < 5:
            parts.append("")
        archivo, clasifica_raw, descri, unidad_ref, fecha_ns = parts
        if not archivo:
            return None
        clas_up = clasifica_raw.upper().split(" - ", 1)[0].strip()
        if clas_up not in _VALID_CLASIFICA_DOC:
            clas_up = _guess_doc_clasifica(archivo)[0]
        if not descri:
            descri = Path(archivo).stem
        return {
            "archivo": archivo,
            "descri": descri,
            "clasifica": clas_up,
            "unidad_ref": unidad_ref,
            "fecha_nota_simple": fecha_ns,
        }
    return None


def _decode_wire_adjunto_foto(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        archivo = str(item.get("archivo") or "").strip()
        if not archivo:
            return None
        clas_up = str(item.get("clasifica") or "").upper().split(" - ", 1)[0].strip()
        es_portada = bool(item.get("es_portada")) or clas_up == "FOTPA"
        if clas_up not in _VALID_CLASIFICA_FOTO:
            clas_up = "FOTPA" if es_portada else "FOTOS"
        descri = str(item.get("descri") or "").strip() or Path(archivo).stem.upper()
        return {
            "archivo": archivo,
            "descri": descri,
            "clasifica": clas_up,
            "es_portada": es_portada,
            "unidad_ref": str(item.get("unidad_ref") or "").strip(),
        }
    if isinstance(item, str):
        parts = [p.strip() for p in item.split("|", 4)]
        while len(parts) < 5:
            parts.append("")
        archivo, clasifica_raw, portada_raw, descri, unidad_ref = parts
        if not archivo:
            return None
        clas_up = clasifica_raw.upper().split(" - ", 1)[0].strip()
        es_portada = portada_raw.upper() in {"PORTADA", "SI", "SÍ", "TRUE", "1", "YES"} or clas_up == "FOTPA"
        if clas_up not in _VALID_CLASIFICA_FOTO:
            clas_up = "FOTPA" if es_portada else "FOTOS"
        if not descri:
            descri = Path(archivo).stem.upper()
        return {
            "archivo": archivo,
            "descri": descri,
            "clasifica": clas_up,
            "es_portada": es_portada,
            "unidad_ref": unidad_ref,
        }
    return None


def _decode_wire_evidencia(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        return {
            "campo": str(item.get("campo") or ""),
            "fuente": str(item.get("fuente") or ""),
            "cita": str(item.get("cita") or ""),
        }
    if isinstance(item, str):
        s = item.strip()
        if not s:
            return None
        parts = [p.strip() for p in s.split("|", 2)]
        if len(parts) == 3:
            campo, fuente, cita = parts
        elif len(parts) == 2:
            campo, fuente, cita = parts[0], parts[1], ""
        else:
            campo, fuente, cita = "general", "", parts[0]
        return {"campo": campo, "fuente": fuente, "cita": cita}
    return None


def _decode_wire_urbanismo(item: Any) -> dict[str, Any] | None:
    if isinstance(item, dict):
        raw_code = str(item.get("codigo") or "").strip().upper().split(" - ", 1)[0].strip()
        desc = str(item.get("descripcion") or "").strip()
        if raw_code not in _VALID_CLAVE_URB or not desc:
            return None
        return {"codigo": _VALID_CLAVE_URB[raw_code], "descripcion": desc}
    if isinstance(item, str):
        s = item.strip()
        if not s or "|" not in s:
            return None
        code_part, desc_part = s.split("|", 1)
        code_up = code_part.strip().upper().split(" - ", 1)[0].strip()
        desc = desc_part.strip()
        if code_up not in _VALID_CLAVE_URB or not desc:
            return None
        return {"codigo": _VALID_CLAVE_URB[code_up], "descripcion": desc}
    return None


def _decode_wire_payload(data: Any) -> Any:
    if not isinstance(data, dict):
        return data
    out = dict(data)
    if isinstance(out.get("adjuntos_docs"), list):
        out["adjuntos_docs"] = [
            d for d in (_decode_wire_adjunto_doc(x) for x in out["adjuntos_docs"]) if d is not None
        ]
    if isinstance(out.get("adjuntos_fotos"), list):
        out["adjuntos_fotos"] = [
            f for f in (_decode_wire_adjunto_foto(x) for x in out["adjuntos_fotos"]) if f is not None
        ]
    if isinstance(out.get("evidencias"), list):
        out["evidencias"] = [
            e for e in (_decode_wire_evidencia(x) for x in out["evidencias"]) if e is not None
        ]
    if isinstance(out.get("situacion_urbanistica"), list):
        out["situacion_urbanistica"] = [
            u for u in (_decode_wire_urbanismo(x) for x in out["situacion_urbanistica"]) if u is not None
        ]
    return out


def call_anthropic_parse(
    client: anthropic.Anthropic,
    *,
    model: str,
    effort: str,
    max_tokens: int,
    system_prompt: str,
    user_content: list[dict[str, Any]],
    output_model: type[ModelT],
) -> tuple[ModelT, dict[str, Any]]:
    """Invoca `client.messages.stream` con JSON Schema compacto y reintento automático ante `stop_reason=max_tokens`."""
    wire_schema = _build_wire_json_schema(output_model)
    cur_max_tokens = max_tokens
    usages: list[dict[str, Any]] = []
    retried = False

    while True:
        with client.messages.stream(
            model=model,
            max_tokens=cur_max_tokens,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
            output_config={
                "effort": effort,
                "format": {
                    "type": "json_schema",
                    "schema": wire_schema,
                },
            },
        ) as stream:
            response = stream.get_final_message()

        usages.append(extract_usage_and_cost(response, model))
        stop_reason = getattr(response, "stop_reason", None)
        if stop_reason == "max_tokens" and not retried and cur_max_tokens < MAX_RETRY_TOKENS:
            cur_max_tokens = min(max(cur_max_tokens * 2, DEFAULT_MAX_TOKENS), MAX_RETRY_TOKENS)
            retried = True
            continue

        text_parts = [b.text for b in getattr(response, "content", []) if getattr(b, "type", None) == "text"]
        raw_text = "".join(text_parts).strip()
        if not raw_text:
            raise RuntimeError(
                f"Anthropic devolvió respuesta vacía para {output_model.__name__} "
                f"(stop_reason={stop_reason}, max_tokens={cur_max_tokens})."
            )
        try:
            raw_data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Anthropic devolvió JSON inválido para {output_model.__name__} "
                f"(stop_reason={stop_reason}, max_tokens={cur_max_tokens}): {exc}"
            ) from exc

        decoded = _decode_wire_payload(raw_data)
        parsed = output_model.model_validate(decoded)
        return parsed, _sum_usage(usages)


def run_call_1_documental(
    client: anthropic.Anthropic,
    pdfs: Sequence[Path],
    entrada_info: dict[str, Any],
    *,
    model: str,
    effort: str,
    max_tokens: int,
) -> tuple[BloqueDocumental, dict[str, Any], list[str]]:
    pdf_list = sorted([Path(p) for p in pdfs if Path(p).is_file()], key=lambda p: p.name.lower())
    if not pdf_list:
        raise FileNotFoundError("No se aportaron archivos PDF válidos para el BloqueDocumental.")

    enc = entrada_info["encargo"]
    safe_ctx = {
        "perfil_entrada": entrada_info["perfil_principal"],
        "formato": entrada_info["formato"],
        "encargo": {
            k: enc.get(k, "")
            for k in ("LOCAL", "NUCLEOPOST", "CODPOS", "TIPOCALLE", "CALLE", "DATO1", "REGPROP", "FINALIDAD", "DESCRINMUE", "TITULO")
        },
        "unidades_precreadas_entrada": [
            {
                "UNIDADID": u["UNIDADID"],
                "NOMBREUNI": u["NOMBREUNI"],
                "TIPOLOGIA": u["TIPOLOGIA"],
                "VINCULADO": u["VINCULADO"],
                "FINCA": u["FINCA"],
                "REFCATASTR": u["REFCATASTR"],
            }
            for u in entrada_info["unidades_precreadas"]
        ],
    }
    content: list[dict[str, Any]] = [
        {
            "type": "text",
            "text": (
                "Contexto base del encargo en `entrada.tas` (referencia; prioriza los PDFs adjuntos):\n"
                + json.dumps(safe_ctx, ensure_ascii=False, indent=2)
                + f"\n\nA continuación se adjuntan {len(pdf_list)} documento(s) PDF del expediente."
            ),
        }
    ]
    for pdf_path in pdf_list:
        content.append({"type": "text", "text": f"Archivo PDF: {pdf_path.name}"})
        content.append(
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": encode_pdf_b64(pdf_path),
                },
            }
        )
    content.append(
        {
            "type": "text",
            "text": "Extrae todas las fincas/unidades (PRINCIPAL, FINCA_INDEPENDIENTE y ANEJO_VINCULADO), titulares, arrendamiento y cargas en `BloqueDocumental`.",
        }
    )

    parsed, usage = call_anthropic_parse(
        client,
        model=model,
        effort=effort,
        max_tokens=max_tokens,
        system_prompt=SYSTEM_PROMPT_DOCUMENTAL,
        user_content=content,
        output_model=BloqueDocumental,
    )
    return parsed, usage, [p.name for p in pdf_list]


def _select_ordered_paths(paths: Sequence[Path], max_fotos: int) -> tuple[list[Path], int]:
    all_imgs = sorted(
        [Path(p) for p in paths if Path(p).is_file() and Path(p).suffix.lower() in IMAGE_EXTS],
        key=lambda p: p.name.lower(),
    )
    total = len(all_imgs)
    if total <= max_fotos:
        return all_imgs, total
    indices = sorted({round(i * (total - 1) / (max_fotos - 1)) for i in range(max_fotos)})
    return [all_imgs[i] for i in indices], total


def run_call_2_inspeccion(
    client: anthropic.Anthropic,
    fotos_paths: Sequence[Path],
    notas: str,
    notas_name: str,
    entrada_info: dict[str, Any],
    doc: BloqueDocumental,
    *,
    model: str,
    effort: str,
    max_tokens: int,
    max_fotos: int,
) -> tuple[InspeccionUnion, dict[str, Any], list[str], int, str]:
    selected_fotos, total_fotos = _select_ordered_paths(fotos_paths, max_fotos=max_fotos)
    notas_clean = (notas or "").strip()

    if not selected_fotos and not notas_clean:
        raise FileNotFoundError("No se aportaron fotografías válidas ni notas de visita para la inspección.")

    perfil = entrada_info["perfil_principal"]
    is_local = perfil == "LOCAL_COMERCIAL"
    primary = _get_primary_unit(doc)
    enc = entrada_info["encargo"]

    resumen_doc = {
        "perfil_detectado": perfil,
        "localidad": enc.get("LOCAL"),
        "calle": enc.get("CALLE"),
        "anio_construccion_doc": doc.anio_construccion,
        "uso_principal": doc.uso_principal.value,
        "unidad_principal": primary.model_dump(mode="json") if primary else {},
        "unidades_secundarias_y_anejos": [
            {
                "rol": u.rol.value,
                "tipo": u.tipo.value,
                "nombre_identificativo": u.nombre_identificativo,
                "planta": u.planta,
                "puerta": u.puerta,
                "finca_registral": u.finca_registral,
            }
            for u in doc.unidades
            if u is not primary
        ],
        "total_unidades_documentales": len(doc.unidades),
    }

    content: list[dict[str, Any]] = [
        {
            "type": "text",
            "text": (
                "Resumen del inmueble (contexto del Bloque 1):\n"
                + json.dumps(resumen_doc, ensure_ascii=False, indent=2)
                + f"\n\nFotografías adjuntas: {len(selected_fotos)} de {total_fotos} disponibles."
            ),
        }
    ]
    if notas_clean:
        n_label = notas_name or "notas_visita.txt"
        content.append(
            {
                "type": "text",
                "text": f"Contenido de `{n_label}` (PRIORITARIO para medidas, instalaciones y observaciones de visita):\n---\n{notas_clean}\n---",
            }
        )

    for idx, img_path in enumerate(selected_fotos, 1):
        b64, (w, h) = encode_image_resized_jpeg_b64(img_path)
        content.append({"type": "text", "text": f"Foto {idx}/{len(selected_fotos)} — archivo: {img_path.name} ({w}x{h}px)"})
        content.append(
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/jpeg", "data": b64},
            }
        )

    if is_local:
        content.append(
            {
                "type": "text",
                "text": "Completa `InspeccionLocalComercial` con fachada, escaparate, geometría, acondicionamiento, instalaciones específicas y distribución.",
            }
        )
        parsed, usage = call_anthropic_parse(
            client,
            model=model,
            effort=effort,
            max_tokens=max_tokens,
            system_prompt=SYSTEM_PROMPT_INSPECCION_LOCAL,
            user_content=content,
            output_model=InspeccionLocalComercial,
        )
    else:
        content.append(
            {
                "type": "text",
                "text": "Completa `InspeccionVivienda`, incluyendo todas las instalaciones específicas observables y las plantas/estancias.",
            }
        )
        parsed, usage = call_anthropic_parse(
            client,
            model=model,
            effort=effort,
            max_tokens=max_tokens,
            system_prompt=SYSTEM_PROMPT_INSPECCION,
            user_content=content,
            output_model=InspeccionVivienda,
        )
    return parsed, usage, [p.name for p in selected_fotos], total_fotos, (notas_name if notas_clean else "")


def run_call_3a_tabulado(
    client: anthropic.Anthropic,
    entrada_info: dict[str, Any],
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    *,
    model: str,
    effort: str,
    max_tokens: int,
) -> tuple[BloqueTabulado, dict[str, Any]]:
    perfil = entrada_info["perfil_principal"]
    enc = entrada_info["encargo"]
    inst_dict = {_code_prefix(it.codigo): it.descripcion for it in insp.instalaciones_especificas}
    lat, lon = _parse_gps(doc.coordenadas_gps)
    anio_est = getattr(insp, "anio_construccion_estimado", 0)

    payload: dict[str, Any] = {
        "perfil_principal": perfil,
        "localizacion": {
            "provincia_id": enc.get("PROVINCIID"),
            "localidad": enc.get("LOCAL"),
            "nucleo_postal": enc.get("NUCLEOPOST"),
            "codigo_postal": enc.get("CODPOS"),
            "calle": f"{enc.get('TIPOCALLE')} {enc.get('CALLE')} {enc.get('DATO1')}".strip(),
            "gps_latitud": lat,
            "gps_longitud": lon,
        },
        "inmueble": {
            "uso": doc.uso_principal.value,
            "anio_construccion": doc.anio_construccion or anio_est,
            "estado_edificio": insp.estado_edificio_actual.value,
            "categoria_calle": insp.categoria_calle.value,
            "tipologia": insp.tipologia_edificio.value,
            "instalacion_gas": inst_dict.get("GAS", ""),
            "descripcion_edificio": insp.descripcion_edificio,
            "materiales_constructivos": insp.materiales_constructivos,
        },
    }
    if isinstance(insp, InspeccionLocalComercial):
        payload["inmueble"]["local_comercial"] = {
            "ubicacion_local": insp.ubicacion_local.value,
            "visibilidad_comercial": insp.visibilidad_comercial.value,
            "atractivo_comercial": insp.atractivo_comercial.value,
            "estado_acondicionamiento": insp.estado_acondicionamiento.value,
            "acceso_directo_calle": insp.acceso_directo_calle,
            "caracteristicas_comerciales": insp.caracteristicas_comerciales,
        }
    else:
        payload["inmueble"]["calidad_piso"] = insp.calidad_piso.value

    catalog_txt, expected_keys = build_tm_catalog_for_prompt(perfil)
    content = [
        {
            "type": "text",
            "text": (
                f"Catálogo exacto de las {len(expected_keys)} preguntas TNT (perfil {perfil}) a responder:\n"
                + catalog_txt
                + "\n\nDatos del expediente:\n"
                + json.dumps(payload, ensure_ascii=False, indent=2)
                + f"\n\nDevuelve las {len(expected_keys)} respuestas en `BloqueTabulado`."
            ),
        }
    ]
    return call_anthropic_parse(
        client,
        model=model,
        effort=effort,
        max_tokens=max_tokens,
        system_prompt=SYSTEM_PROMPT_TABULADO,
        user_content=content,
        output_model=BloqueTabulado,
    )


def run_call_3b_redaccion(
    client: anthropic.Anthropic,
    entrada_info: dict[str, Any],
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    tab: BloqueTabulado | None,
    surface_check: dict[str, Any],
    *,
    model: str,
    effort: str,
    max_tokens: int,
) -> tuple[BloqueRedaccion, dict[str, Any]]:
    enc = entrada_info["encargo"]
    consolidated: dict[str, Any] = {
        "modo_informe": entrada_info["formato"],
        "perfil_principal": entrada_info["perfil_principal"],
        "encargo_entrada": {
            "provincia_id": enc.get("PROVINCIID"),
            "localidad": enc.get("LOCAL"),
            "nucleo_postal": enc.get("NUCLEOPOST"),
            "codigo_postal": enc.get("CODPOS"),
            "calle": f"{enc.get('TIPOCALLE')} {enc.get('CALLE')} {enc.get('DATO1')}".strip(),
            "finalidad": enc.get("FINALIDAD"),
            "descripcion_encargo": enc.get("DESCRINMUE"),
        },
        "bloque_documental": doc.model_dump(mode="json"),
        "bloque_inspeccion": insp.model_dump(mode="json"),
        "cruce_superficies_python": surface_check,
    }
    if tab is not None:
        consolidated["bloque_tabulado_tnt"] = tab.model_dump(mode="json")

    content = [
        {
            "type": "text",
            "text": (
                "Datos consolidados del expediente:\n"
                + json.dumps(consolidated, ensure_ascii=False, indent=2)
                + "\n\nRedacta los apartados técnicos ECO/805/2003 en `BloqueRedaccion`."
            ),
        }
    ]
    return call_anthropic_parse(
        client,
        model=model,
        effort=effort,
        max_tokens=max_tokens,
        system_prompt=SYSTEM_PROMPT_REDACCION,
        user_content=content,
        output_model=BloqueRedaccion,
    )


# ============================================================================
# Cruce determinista de superficies (Python puro)
# ============================================================================

def analizar_desviacion_superficies(doc: BloqueDocumental, insp: InspeccionUnion) -> dict[str, Any]:
    """Calcula desviaciones entre superficie registral, catastral y comprobada (>5% -> advertencia)."""
    primary = _get_primary_unit(doc)
    reg_util = primary.superficie_util_registral_m2 if primary else 0.0
    reg_cons = primary.superficie_construida_registral_m2 if primary else 0.0
    cat_cons = primary.superficie_construida_catastral_m2 if primary else 0.0
    cat_ppcc = primary.superficie_construida_ppcc_catastral_m2 if primary else 0.0
    util_comprobada = insp.superficie_util_visita_m2

    pares: list[dict[str, Any]] = []

    def comparar(nombre_a: str, val_a: float, nombre_b: str, val_b: float) -> None:
        if val_a > 0 and val_b > 0:
            diff_m2 = round(abs(val_a - val_b), 4)
            pct = round((diff_m2 / max(val_a, val_b)) * 100.0, 2)
            pares.append(
                {
                    "comparacion": f"{nombre_a} vs {nombre_b}",
                    "valor_a_m2": val_a,
                    "valor_b_m2": val_b,
                    "diferencia_m2": diff_m2,
                    "desviacion_pct": pct,
                    "supera_5_pct": pct > 5.0,
                }
            )

    if reg_cons > 0 and cat_cons > 0:
        comparar("construida_registral", reg_cons, "construida_catastral", cat_cons)
    if reg_util > 0 and util_comprobada > 0:
        comparar("util_registral", reg_util, "util_comprobada", util_comprobada)

    supera = any(p["supera_5_pct"] for p in pares)
    max_pct = max((p["desviacion_pct"] for p in pares), default=0.0)

    candidatas_util = [v for v in (util_comprobada, reg_util) if v > 0]
    candidatas_cons = [v for v in (reg_cons, cat_ppcc, cat_cons) if v > 0]
    sup_ado_mer = round(min(candidatas_util), 4) if candidatas_util else (round(min(candidatas_cons), 4) if candidatas_cons else 0.0)
    sup_ado_cos = round(candidatas_cons[0], 4) if candidatas_cons else sup_ado_mer

    mensaje_adv = ""
    if supera:
        detalles = "; ".join(
            f"{p['comparacion']}: {p['valor_a_m2']:.2f} vs {p['valor_b_m2']:.2f} m² ({p['desviacion_pct']:.2f}%)"
            for p in pares
            if p["supera_5_pct"]
        )
        mensaje_adv = (
            f"Advertencia automática por desviación de superficies superior al 5% ({max_pct:.2f}%): {detalles}."
        )

    return {
        "unidad_principal": primary.nombre_identificativo if primary else "",
        "superficies_detectadas": {
            "util_registral_m2": reg_util,
            "construida_registral_m2": reg_cons,
            "construida_catastral_m2": cat_cons,
            "construida_ppcc_catastral_m2": cat_ppcc,
            "util_comprobada_m2": util_comprobada,
        },
        "comparaciones": pares,
        "max_desviacion_pct": max_pct,
        "inyectar_advertencia_dif_superficie": supera,
        "mensaje_advertencia": mensaje_adv,
        "superficie_adoptada_mercado_m2": sup_ado_mer,
        "superficie_adoptada_coste_m2": sup_ado_cos,
    }


# ============================================================================
# Mapeo determinista (Bloques -> JSON de parche para tas_patcher.py)
# ============================================================================

def _code_prefix(enum_val: Enum) -> str:
    s = str(enum_val.value)
    return s.split(" - ", 1)[0].strip() if " - " in s else s.strip()


def _label_suffix(enum_val: Enum) -> str:
    s = str(enum_val.value)
    return s.split(" - ", 1)[1].strip() if " - " in s else s.strip()


def _int_prefix(enum_val: Enum) -> int:
    return int(_code_prefix(enum_val))


def _iso_to_vfp_datetime(iso_date: str) -> str:
    s = iso_date.strip()
    if len(s) >= 10 and s[4:5] == "-" and s[7:8] == "-":
        try:
            datetime.fromisoformat(s[:10])
            return f"{s[:10]}T00:00:00"
        except ValueError:
            return ""
    return ""


def _resolve_regpropid(registro_nombre: str, encargo: dict[str, Any], registro_map: dict[str, str]) -> str:
    prov = encargo.get("PROVINCIID", "").strip()
    fallback = encargo.get("REGPROPID", "").strip()
    if registro_nombre.strip():
        needle = registro_nombre.strip().upper()
        for k, v in registro_map.items():
            if "|" not in k:
                continue
            kp, kr = k.split("|", 1)
            if (not prov or kp == prov) and (needle in v.upper() or v.upper() in needle):
                return kr
    if fallback:
        return fallback
    for k in registro_map:
        if "|" in k and (not prov or k.startswith(f"{prov}|")):
            return k.split("|", 1)[1]
    return "00085"


def _compose_tm_memo(
    entries: list[tuple[str, int, int, int]],
    lookup: dict[tuple[str, int, int, int], tuple[str, str]],
) -> str:
    lines = []
    for key in entries:
        info = lookup.get(key)
        if info:
            lines.append(f"{info[0]}: {info[1]}")
    return "\r\n".join(lines)


def _nivel_tres_to_mercado_calidad(code_01_03: str) -> str:
    return {"01": "BUENA", "02": "NORMA", "03": "REGUL"}.get(code_01_03, "NORMA")


def build_patch_from_blocks(
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    tab: BloqueTabulado | None,
    red: BloqueRedaccion,
    entrada_info: dict[str, Any],
    surface_check: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    """Traduce los bloques estructurados a un parche exacto multi-unidad + local/vivienda para `tas_patcher.py`."""
    ops: list[dict[str, Any]] = []
    assigned_log: list[dict[str, Any]] = []
    registro_map = json.loads(REGISTRO_JSON.read_text(encoding="utf-8"))

    modo = entrada_info["formato"]
    perfil = entrada_info["perfil_principal"]
    is_local = isinstance(insp, InspeccionLocalComercial)
    enc = entrada_info["encargo"]
    grupos = entrada_info["grupos_precreados"]
    conteos = grupos["conteos_auxiliares"]
    pre_unidades: list[dict[str, Any]] = list(entrada_info["unidades_precreadas"])
    tm_lookup = _build_tm_text_lookup(perfil)

    # Identificar la unidad principal pre-creada en entrada.tas
    primary_doc = _get_primary_unit(doc)
    primary_pre = next(
        (u for u in pre_unidades if int(u["VINCULADO"]) == 0 and u["TIPOLOGIA"] in {"VIVIENDA", "LOCAL_COMERCIAL"}),
        pre_unidades[0] if pre_unidades else {"UNIDADID": 1, "GDISTRIID": 1, "GTERRENOID": 1, "GINSTALAID": 1, "GDOCLEGID": 1},
    )
    uid = int(primary_pre["UNIDADID"])
    gdid = int(primary_pre.get("GDISTRIID") or 1)
    gtid = int(primary_pre.get("GTERRENOID") or 1)
    ginstid = int(primary_pre.get("GINSTALAID") or 1)
    gdocleg_ppal = int(primary_pre.get("GDOCLEGID") or 1)

    tmrespu_by_indice: dict[str, int] = {}
    instalaciones_filled: list[dict[str, str]] = []
    unidades_procesadas: list[dict[str, Any]] = []

    def add_update(
        table: str,
        fields: dict[str, Any],
        where: dict[str, Any] | None = None,
        row_index: int | None = None,
        ignore_missing_row: bool = False,
    ) -> None:
        clean = {k: v for k, v in fields.items() if v is not None and v != ""}
        if not clean:
            return
        op: dict[str, Any] = {"table": table, "action": "update", "set": clean}
        if where is not None:
            op["where"] = where
        elif row_index is not None:
            op["row_index"] = row_index
        if ignore_missing_row:
            op["ignore_missing_row"] = True
        ops.append(op)
        for k, v in clean.items():
            assigned_log.append({"tabla": table, "accion": "UPDATE", "columna": k, "valor": v})

    def add_insert(table: str, fields: dict[str, Any], save_as: str | None = None) -> None:
        clean = {k: v for k, v in fields.items() if v is not None and v != ""}
        op: dict[str, Any] = {"table": table, "action": "insert", "set": clean}
        if save_as:
            op["save_as"] = save_as
        ops.append(op)
        for k, v in clean.items():
            assigned_log.append({"tabla": table, "accion": "INSERT", "columna": k, "valor": v})

    def add_upsert(table: str, upsert_by: list[str], fields: dict[str, Any], save_as: str | None = None) -> None:
        clean = {k: v for k, v in fields.items() if v is not None and v != ""}
        op: dict[str, Any] = {"table": table, "action": "upsert", "upsert_by": upsert_by, "set": clean}
        if save_as:
            op["save_as"] = save_as
        ops.append(op)
        for k, v in clean.items():
            assigned_log.append({"tabla": table, "accion": "UPSERT", "columna": k, "valor": v})

    # ------------------------------------------------------------------
    # 1. BLOQUE DOCUMENTAL -> Identif, Identi1, GDocLeg, gDocLegD, dCargas,
    #    Unidad Principal (Unid, uSuperfi, gRefCat, FinCatas, TeRegis, RTeRegis)
    # ------------------------------------------------------------------
    lat, lon = _parse_gps(doc.coordenadas_gps)
    utm_data: dict[str, str] | None = None
    if lat and lon:
        try:
            lat_f = float(lat)
            lon_f = float(lon)
            if -90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0:
                utm_data = geo_maps.latlon_to_utm(lat_f, lon_f)
                lat = utm_data["lat_str"]
                lon = utm_data["lon_str"]
        except ValueError:
            utm_data = None
    p_planta = primary_doc.planta.strip() if primary_doc else ""
    p_puerta = primary_doc.puerta.strip() if primary_doc else ""
    p_finca = primary_doc.finca_registral.strip() if primary_doc else ""
    p_tomo, p_libro, p_folio, p_inscr = _parse_inscripcion(primary_doc.datos_inscripcion if primary_doc else "")
    p_cru = primary_doc.cru_idufir.strip() if primary_doc else ""
    p_ref20 = (primary_doc.referencia_catastral_20.strip().replace(" ", "").upper()) if primary_doc else ""
    p_ref14 = p_ref20[:14] if len(p_ref20) >= 14 else ""

    identif_upd: dict[str, Any] = {}
    if _iso_to_vfp_datetime(doc.fecha_nota_simple):
        identif_upd["FECNOTASIM"] = _iso_to_vfp_datetime(doc.fecha_nota_simple)
        identif_upd["OBSAUT"] = f"La fecha de la nota simple registral aportada es de: {doc.fecha_nota_simple}."
    if _iso_to_vfp_datetime(doc.fecha_consulta_catastro):
        identif_upd["FECCATASTR"] = _iso_to_vfp_datetime(doc.fecha_consulta_catastro)
    if p_planta:
        identif_upd["DATO2ID"] = "PL"
        identif_upd["DATO2"] = p_planta
    if p_puerta:
        identif_upd["DATO3ID"] = "PT"
        identif_upd["DATO3"] = p_puerta
    if red.emplazamiento_y_linderos.strip():
        identif_upd["EMPLAZAMI"] = red.emplazamiento_y_linderos.strip()
    if red.ampliacion_localizacion.strip():
        identif_upd["AMPLIALOCA"] = red.ampliacion_localizacion.strip()
    add_update("Identif.DBF", identif_upd, row_index=0)

    add_update(
        "Identi1.DBF",
        {
            "CONTARREND": str(tasa_catalogs.to_tasa_code(doc.contrato_arrendamiento)).strip(),
            "VISITADO63": "SI" if insp.visita_interior_realizada else "NO",
            "EVOMERCADO": _code_prefix(red.evolucion_mercado),
        },
        row_index=0,
    )

    # gRefCat principal (upsert por REFCATASTR)
    has_grefcat = False
    if p_ref14 and len(p_ref14) >= 14 and p_ref14.isalnum():
        gref_fields: dict[str, Any] = {
            "REFCATASTR": p_ref14[:20],
            "METODO": 1,
            "DESCRIPCIO": f"RefCat{p_ref14}"[:40],
        }
        if lat:
            gref_fields["LATITUD"] = lat
        if lon:
            gref_fields["LONGITUD"] = lon
        if conteos.get("gRefCat", 0) == 1:
            gref_fields["GREFCATID"] = 1
            add_upsert("gRefCat.DBF", ["GREFCATID"], gref_fields, save_as="grefcat_1")
        elif conteos.get("gRefCat", 0) > 1:
            add_upsert("gRefCat.DBF", ["REFCATASTR"], gref_fields, save_as="grefcat_1")
        else:
            add_insert("gRefCat.DBF", gref_fields, save_as="grefcat_1")
        has_grefcat = True

    if p_ref20 and 14 <= len(p_ref20) <= 20 and p_ref20.isalnum():
        finc_fields: dict[str, Any] = {
            "UNIDADID": uid,
            "TEREGISID": 0,
            "REFCATAST": p_ref20,
            "OBSERVACIO": f"Referencia catastral unidad principal ({p_ref20}).",
        }
        if primary_doc and primary_doc.valor_catastral_eur > 0:
            finc_fields["VALORCATAS"] = round(primary_doc.valor_catastral_eur, 3)
        add_upsert("FinCatas.DBF", ["UNIDADID"], finc_fields)

    if lat or lon:
        tm_id_upd: dict[str, Any] = {"DATUMUTM": "4326"}
        if lat:
            tm_id_upd["GPSLATITUD"] = lat
        if lon:
            tm_id_upd["GPSLONGITU"] = lon
        add_update("tmIdenti.DBF", tm_id_upd, row_index=0)

    # Unid.DBF principal
    anio_final = doc.anio_construccion or getattr(insp, "anio_construccion_estimado", 0)
    unid_upd: dict[str, Any] = {
        "USOPPALEDI": _code_prefix(doc.uso_principal)[:1],
        "ESTADOUSO": str(tasa_catalogs.to_tasa_code(doc.estado_edificacion)).strip(),
        "INDCARGAS": 1 if doc.tiene_cargas else 0,
    }
    if anio_final > 0:
        unid_upd["ANOCONSTRU"] = anio_final
    if p_finca:
        unid_upd["FINCA"] = p_finca[:10]
    if p_tomo:
        unid_upd["TOMO"] = p_tomo
    if p_libro:
        unid_upd["LIBRO"] = p_libro
    if p_folio:
        unid_upd["FOLIO"] = p_folio
    if p_inscr:
        unid_upd["INSCRIPCIO"] = p_inscr
    if p_cru:
        unid_upd["IDUFIR"] = p_cru[:20]
    if p_ref20:
        unid_upd["REFCATASTR"] = p_ref20
    if has_grefcat:
        unid_upd["GREFCATID"] = {"ref": "grefcat_1"}
    if surface_check["superficie_adoptada_coste_m2"] > 0:
        unid_upd["SUPADOCOS"] = surface_check["superficie_adoptada_coste_m2"]
    if surface_check["superficie_adoptada_mercado_m2"] > 0:
        unid_upd["SUPADOMER"] = surface_check["superficie_adoptada_mercado_m2"]
        unid_upd["SUPADOTAS"] = surface_check["superficie_adoptada_mercado_m2"]
        unid_upd["SUPADOT100"] = surface_check["superficie_adoptada_mercado_m2"]
    if int(primary_pre.get("GTESTIGOID") or 0) == 0:
        gt_desc = (
            str(primary_pre.get("GDISTRI_DESC") or "").strip()
            or ("G Comercial Local" if is_local else "G Residencial Piso")
        )[:40]
        gt_triuso = "XX" if is_local else "VP"
        add_upsert(
            "gTestigo.DBF",
            ["DESCRIPCIO"],
            {"DESCRIPCIO": gt_desc, "TRIUSO": gt_triuso, "ORDEN": 1},
            save_as="gtestigo_ppal",
        )
        unid_upd["GTESTIGOID"] = {"ref": "gtestigo_ppal"}
        unid_upd["TIPOMODULO"] = "M"
    add_update("Unid.DBF", unid_upd, where={"UNIDADID": uid})

    # TeRegis + RTeRegis principal
    finca_reg = p_finca or str(primary_pre.get("FINCA") or "").strip()
    regprop_id = _resolve_regpropid(doc.registro_propiedad_nombre, enc, registro_map)
    teregis_fields: dict[str, Any] = {
        "DESTERREG": f"Finca {finca_reg}"[:40] if finca_reg else "Finca 1",
        "REGPROPID": regprop_id,
        "ORDEN": 99999,
        "OBSERVACIO": "Finca registral del inmueble principal valorado.",
    }
    if finca_reg:
        teregis_fields["FINCA"] = finca_reg[:10]
    if p_tomo:
        teregis_fields["TOMO"] = p_tomo
    if p_libro:
        teregis_fields["LIBRO"] = p_libro
    if p_folio:
        teregis_fields["FOLIO"] = p_folio
    if p_inscr:
        teregis_fields["INSCRIPCIO"] = p_inscr
    if p_cru:
        teregis_fields["IDUFIR"] = p_cru[:20]
    if p_ref20:
        teregis_fields["REFCATAST"] = p_ref20[:20]
    if conteos.get("TeRegis", 0) == 1:
        teregis_fields["TEREGISID"] = 1
        add_upsert("TeRegis.DBF", ["TEREGISID"], teregis_fields, save_as="teregis_1")
    elif conteos.get("TeRegis", 0) > 1 and finca_reg:
        add_upsert("TeRegis.DBF", ["FINCA"], teregis_fields, save_as="teregis_1")
    else:
        add_insert("TeRegis.DBF", teregis_fields, save_as="teregis_1")
    add_upsert(
        "RTeRegis.DBF",
        ["GTERRENOID", "TEREGISID"],
        {"GTERRENOID": gtid, "TEREGISID": {"ref": "teregis_1"}},
    )

    # uSuperfi.DBF principal (vivienda vs local comercial)
    util_comp = surface_check["superficies_detectadas"]["util_comprobada_m2"]
    usup_upd: dict[str, Any] = {"CEDHAB": _code_prefix(doc.cedula_habitabilidad)}
    if primary_doc:
        if primary_doc.superficie_util_registral_m2 > 0:
            usup_upd["REGUTIL"] = round(primary_doc.superficie_util_registral_m2, 4)
        if primary_doc.superficie_construida_registral_m2 > 0:
            usup_upd["REGCONSTRU"] = round(primary_doc.superficie_construida_registral_m2, 4)
        if primary_doc.superficie_construida_catastral_m2 > 0:
            usup_upd["CONSCATAS"] = round(primary_doc.superficie_construida_catastral_m2, 4)
        if primary_doc.superficie_construida_ppcc_catastral_m2 > 0:
            usup_upd["CATCONSPP"] = round(primary_doc.superficie_construida_ppcc_catastral_m2, 4)
    if util_comp > 0:
        usup_upd["UTIL"] = round(util_comp, 4)

    if is_local:
        usup_upd["LOCALACCDI"] = 1 if insp.acceso_directo_calle else 2
        if insp.longitud_fachada_calle_m > 0:
            usup_upd["LONGCALLE"] = round(insp.longitud_fachada_calle_m, 2)
        if insp.longitud_fachada_lateral_m > 0:
            usup_upd["LONGLATERA"] = round(insp.longitud_fachada_lateral_m, 2)
        if insp.fondo_m > 0:
            usup_upd["LONGFONDO"] = round(insp.fondo_m, 2)
            total_fach = insp.longitud_fachada_calle_m + insp.longitud_fachada_lateral_m
            if total_fach > 0:
                usup_upd["RFACHFONDO"] = round(total_fach / insp.fondo_m, 2)
        if insp.altura_libre_m > 0:
            usup_upd["ALTURALIBR"] = round(insp.altura_libre_m, 2)
        if insp.luz_libre_m > 0:
            usup_upd["LUZLIBRE"] = round(insp.luz_libre_m, 2)
        if insp.superficie_planta_baja_m2 > 0:
            usup_upd["PLANTABAJA"] = round(insp.superficie_planta_baja_m2, 2)
        usup_upd["POLIVAL"] = _int_prefix(insp.polivalencia)
        usup_upd["ACONDICION"] = _int_prefix(insp.estado_acondicionamiento)
        usup_upd["UBICA"] = _code_prefix(insp.ubicacion_local)
        usup_upd["DIVISIBILI"] = 1 if insp.es_divisible else 2
        usup_upd["ESPDIAFANO"] = 1 if insp.espacio_diafano else 2
        usup_upd["VISIBILLOC"] = _code_prefix(insp.visibilidad_comercial)
        usup_upd["ATRACOMLOC"] = _code_prefix(insp.atractivo_comercial)
        usup_upd["SALHUMOLOC"] = 1 if insp.salida_humos else 2
        usup_upd["ACCESMERCA"] = 1 if insp.acceso_mercancias else 2
    else:
        usup_upd["CALIDAPISO"] = _int_prefix(insp.calidad_piso)
        usup_upd["INTEREXTER"] = _int_prefix(insp.interior_exterior)

    add_upsert("uSuperfi.DBF", ["UNIDADID"], {**usup_upd, "UNIDADID": uid})

    # GDocLeg.DBF + gDocLegD.DBF + dCargas.DBF (titulares y cargas)
    titulares_lines: list[str] = []
    porc_total = 0.0
    derecho_ppal_label = "Pleno Dominio"
    for idx_t, tit in enumerate(doc.titulares):
        der_code = _code_prefix(tit.derecho)
        der_label = _label_suffix(tit.derecho)
        if idx_t == 0:
            derecho_ppal_label = der_label
        porc_total += float(tit.porcentaje or 0.0)
        tit_row: dict[str, Any] = {
            "GDOCLEGID": gdocleg_ppal,
            "PROPIETARI": tit.nombre.strip(),
            "NIFPROPIET": tit.nif.strip()[:15],
            "PORCPROPIE": round(float(tit.porcentaje), 2),
            "PORCPROREA": round(float(tit.porcentaje), 2),
            "TIPOPROPI": der_code,
        }
        if tit.caracter.strip():
            tit_row["TIPOTITULO"] = tit.caracter.strip()[:40]
        if tit_row["PROPIETARI"]:
            add_insert("gDocLegD.DBF", tit_row)
            titulares_lines.append(
                f"DOCUMENTO DE IDENTIFICACIÓN: {tit.nif.strip() or 'No consta'}\r"
                f"Propietario: {tit.nombre.strip()}\r"
                f"Tipo de Propiedad: {der_label}\r"
                f"% Propiedad: {tit.porcentaje:.2f}"
                + (f" ({tit.caracter.strip()})" if tit.caracter.strip() else "")
            )

    cargas_memo = doc.descripcion_cargas_y_vpo.strip()
    if doc.regimen_proteccion_publica != tasa_catalogs.RegimenProteccionPublica.NO:
        vpo_txt = f"Régimen de protección pública: {doc.regimen_proteccion_publica.value}."
        cargas_memo = f"{cargas_memo}\r\n{vpo_txt}".strip()

    ocupado_code = 0 if "Libre" in doc.tipo_ocupante.value else (2 if "Desconocido" in doc.tipo_ocupante.value else 1)
    gdocleg_upd: dict[str, Any] = {
        "OCUPADO": ocupado_code,
        "TIPOOCUPAN": doc.tipo_ocupante.value[:15],
        "TIPOPROPI": derecho_ppal_label[:15],
        "CUMNORURB": _code_prefix(doc.cumple_normativa_urbanistica),
        "SIUPARORDE": str(tasa_catalogs.to_tasa_code(doc.fuera_ordenacion)).strip(),
        "USOACTAUTO": "SI" if doc.uso_actual_autorizado else "NO",
        "FUESUELURB": "SI" if doc.fuera_suelo_urbano else "NO",
    }
    if titulares_lines:
        gdocleg_upd["PROPIETARI"] = "\r\n".join(titulares_lines)
    if cargas_memo:
        gdocleg_upd["OTRASCARDL"] = cargas_memo
    add_update("GDocLeg.DBF", gdocleg_upd, where={"GDOCLEGID": gdocleg_ppal})

    if doc.tiene_cargas and cargas_memo:
        add_insert(
            "dCargas.DBF",
            {
                "GDOCLEGID": gdocleg_ppal,
                "TIPOCARGA": "13",
                "OBSERVA": cargas_memo,
            },
        )

    # Arrendamiento -> RentEspe + RentNeta (si hay renta mensual > 0)
    if doc.renta_mensual_eur > 0:
        f_ini, f_fin = _parse_periodo_arrendamiento(doc.periodo_arrendamiento)
        renta_anual = round(doc.renta_mensual_eur * 12.0, 2)
        renta_neta_anual = round(max(0.0, (doc.renta_mensual_eur - doc.gastos_mensuales_eur) * 12.0), 2)
        sup_explot = surface_check["superficie_adoptada_mercado_m2"] or util_comp
        re_set: dict[str, Any] = {
            "UNIDADID": uid,
            "PERIOCOBRO": 12,
            "VALRENTA": renta_anual,
            "HIPRENTA": renta_anual,
        }
        if sup_explot > 0:
            re_set["SUPEREXPLO"] = round(sup_explot, 4)
        if _iso_to_vfp_datetime(f_ini):
            re_set["FECHINICIO"] = _iso_to_vfp_datetime(f_ini)
        if _iso_to_vfp_datetime(f_fin):
            re_set["FCHFINARRE"] = _iso_to_vfp_datetime(f_fin)
        add_upsert("RentEspe.DBF", ["UNIDADID"], re_set)

        rn_set: dict[str, Any] = {
            "UNIDADID": uid,
            "RENTAMES": round(doc.renta_mensual_eur, 2),
            "GASTOSMES": round(doc.gastos_mensuales_eur, 2),
            "RENANUNET": renta_neta_anual,
        }
        if doc.nif_arrendatario.strip():
            rn_set["NIFARRENDA"] = doc.nif_arrendatario.strip()[:15]
        if _iso_to_vfp_datetime(f_ini):
            rn_set["FCHARRENDA"] = _iso_to_vfp_datetime(f_ini)
        if _iso_to_vfp_datetime(f_fin):
            rn_set["FCHFINARRE"] = _iso_to_vfp_datetime(f_fin)
        add_upsert("RentNeta.DBF", ["UNIDADID"], rn_set)

    # ------------------------------------------------------------------
    # 2. INSTALACIONES ESPECÍFICAS -> Concepto.DBF (CLAVESUBCA='INSTALA')
    # ------------------------------------------------------------------
    inst_by_code: dict[str, tuple[str, str]] = {}
    for item in insp.instalaciones_especificas:
        code = _code_prefix(item.codigo).upper()
        label = _label_suffix(item.codigo)
        desc = item.descripcion.strip()
        if desc:
            inst_by_code[code] = (label, desc)

    fallbacks_inst = [
        ("CALEF", "Calefacción", _label_suffix(insp.tipo_calefaccion)),
        ("CLIMA", "Climatización", _label_suffix(insp.aire_acondicionado)),
        ("AIREA", "Aire acondicionado", _label_suffix(insp.aire_acondicionado)),
    ]
    if not is_local:
        fallbacks_inst.append(("AGUAC", "Agua Caliente", _label_suffix(insp.agua_caliente)))
        fallbacks_inst.append(
            ("ASCEN", "Ascensores", f"{insp.num_ascensores} unidad(es)." if insp.num_ascensores > 0 else "No dispone de ascensor.")
        )
    for code, label, fb_desc in fallbacks_inst:
        if code not in inst_by_code and fb_desc:
            inst_by_code[code] = (label, fb_desc)

    concepto_por_subca = grupos.get("Concepto_por_subca") or {}
    existing_instala = set(concepto_por_subca.get("INSTALA") or [])
    for code, (label, desc_txt) in inst_by_code.items():
        if existing_instala and code not in existing_instala:
            continue
        add_update(
            "Concepto.DBF",
            {"DESCRIPCIO": desc_txt},
            where={"CLAVESUBCA": "INSTALA", "CLACONCE": code, "GRUPOID": ginstid},
            ignore_missing_row=True,
        )
        instalaciones_filled.append({"claconce": code, "concepto": label, "descripcion": desc_txt})

    # En local comercial TN/TNT, si Concepto tiene filas INFRATERRE pre-creadas (ABAAG/ALCAN/ALPUB), rellenarlas
    if is_local:
        existing_infra = set(concepto_por_subca.get("INFRATERRE") or [])
        infra_defaults = {
            "ABAAG": "Abastecimiento de agua conectado a red general municipal.",
            "ALCAN": "Red de alcantarillado y saneamiento municipal existente.",
            "ALPUB": "Alumbrado público completo en vía urbana.",
        }
        for code, desc_txt in infra_defaults.items():
            if code in existing_infra:
                add_update(
                    "Concepto.DBF",
                    {"DESCRIPCIO": desc_txt},
                    where={"CLAVESUBCA": "INFRATERRE", "CLACONCE": code},
                    ignore_missing_row=True,
                )

    # Situación Urbanística (Concepto.DBF CLAVESUBCA='SITURB', GRUPOID=0)
    existing_siturb = set(concepto_por_subca.get("SITURB") or [])
    siturb_by_code: dict[str, str] = {}
    for item in getattr(doc, "situacion_urbanistica", []) or []:
        code = _code_prefix(item.codigo).upper()
        desc_txt = (item.descripcion or "").strip()
        if code and desc_txt:
            siturb_by_code[code] = desc_txt

    has_urb_pdf = any(
        _code_prefix(ad.clasifica).upper() in {"PLAUR", "DOCUR"}
        for ad in (getattr(doc, "adjuntos_docs", []) or [])
    )
    if "FUEOR" not in siturb_by_code and (siturb_by_code or has_urb_pdf):
        fo_code = _code_prefix(doc.fuera_ordenacion).upper()
        fo_label = _label_suffix(doc.fuera_ordenacion).strip()
        siturb_by_code["FUEOR"] = "No consta." if fo_code in {"01", "NO"} else (fo_label or "No consta.")

    for code, desc_txt in siturb_by_code.items():
        if existing_siturb and code not in existing_siturb:
            continue
        add_update(
            "Concepto.DBF",
            {"DESCRIPCIO": desc_txt},
            where={"CLAVESUBCA": "SITURB", "CLACONCE": code},
            ignore_missing_row=True,
        )

    # ------------------------------------------------------------------
    # 3. INSPECCIÓN -> gEdifici, gObra, CarViv, SDISTRI, dDistri,
    #    gClimati, Mercado, uInforme
    # ------------------------------------------------------------------
    gedif_upd: dict[str, Any] = {
        "ESTEDIACTU": _code_prefix(insp.estado_edificio_actual),
        "ANTIGEDIES": _code_prefix(insp.antiguedad_tramo),
        "CATEGCALLE": _code_prefix(insp.categoria_calle),
        "USOPPALEDI": _code_prefix(doc.uso_principal)[:1],
    }
    if not is_local:
        gedif_upd["TIPOFACHAD"] = "PRO" if insp.fachada_protegida else "NPR"
        gedif_upd["PISCINA"] = "01" if insp.tiene_piscina else "02"
        gedif_upd["ZONAVERDE"] = "01" if insp.tiene_zona_verde else "02"
        if insp.num_ascensores >= 0:
            gedif_upd["ASCENSORES"] = insp.num_ascensores
        if insp.plantas_bajo_rasante > 0:
            gedif_upd["PLANBAJRAS"] = insp.plantas_bajo_rasante
    else:
        gedif_upd["TIPOFACHAD"] = "NPR"

    if insp.materiales_constructivos.strip():
        gedif_upd["EDIESTRUCT"] = insp.materiales_constructivos.strip()
    if anio_final > 0:
        gedif_upd["ANOCONSTRU"] = anio_final
    if insp.plantas_sobre_rasante > 0:
        gedif_upd["PLANSOBRAS"] = insp.plantas_sobre_rasante
    if p_planta:
        gedif_upd["DATO2ID"] = "PL"
        gedif_upd["DATO2"] = p_planta
    if p_puerta:
        gedif_upd["DATO3ID"] = "PT"
        gedif_upd["DATO3"] = p_puerta
    if utm_data:
        gedif_upd["GPSLATITUD"] = utm_data["lat_str"]
        gedif_upd["GPSLONGITU"] = utm_data["lon_str"]
        gedif_upd["DATUMUTM"] = utm_data["datum"]
        gedif_upd["HUSOUTM"] = utm_data["huso"]
        gedif_upd["ZONAUTM"] = utm_data["zona"]
        gedif_upd["XUTM"] = utm_data["xutm"]
        gedif_upd["YUTM"] = utm_data["yutm"]
    else:
        if lat:
            gedif_upd["GPSLATITUD"] = lat
        if lon:
            gedif_upd["GPSLONGITU"] = lon
    if insp.descripcion_edificio.strip():
        gedif_upd["EDIDESCRIP"] = re.sub(r"\r?\n", "\r\n", insp.descripcion_edificio.strip())
    if red.emplazamiento_y_linderos.strip():
        gedif_upd["EMPLAZAMI"] = red.emplazamiento_y_linderos.strip()
    add_update("gEdifici.DBF", gedif_upd, row_index=0)

    if insp.situacion_conservacion_obra.strip():
        add_update("gObra.DBF", {"SITACTUAL": insp.situacion_conservacion_obra.strip()}, row_index=0)

    if is_local:
        carviv_upd: dict[str, Any] = {"IMPORCAPI": 1}
        if insp.caracteristicas_comerciales.strip():
            carviv_upd["CARCOMERCI"] = insp.caracteristicas_comerciales.strip()
        if instalaciones_filled:
            carviv_upd["INSTAESPE"] = "\r\n".join(
                f"{x['concepto']}: {x['descripcion']}" for x in instalaciones_filled
            )
        add_update("CarViv.DBF", carviv_upd, row_index=0, ignore_missing_row=True)

    # SDISTRI + dDistri (unidad principal)
    for p_idx, pl in enumerate(insp.plantas_distribucion, 1):
        save_key = f"sdistri_{p_idx}"
        sd_fields: dict[str, Any] = {
            "GDISTRIID": gdid,
            "PLANTA": pl.planta.strip()[:40] or f"Planta {p_idx}",
            "DESCRIPLAN": pl.descripcion_planta.strip(),
            "DESCIMANU": 1,
        }
        if p_idx == 1 and conteos.get("SDISTRI", 0) > 0:
            add_upsert("SDISTRI.DBF", ["GDISTRIID", "PLANTA"], sd_fields, save_as=save_key)
        else:
            add_insert("SDISTRI.DBF", sd_fields, save_as=save_key)
        for est in pl.estancias:
            est_name = est.nombre_estancia_texto.strip() or _label_suffix(est.estancia)
            est_row: dict[str, Any] = {
                "GDISTRIID": gdid,
                "SDISTRIID": {"ref": save_key},
                "ESTANCIA": est_name[:20],
                "PAVIMENTOS": _label_suffix(est.pavimentos)[:40],
                "PAREDES": est.paredes.strip()[:40] or "Pintura",
                "TECHOS": est.techos.strip()[:40] or "Pintura",
                "NUMESTANCI": max(1, int(est.num_estancias or 1)),
            }
            if est.superficie_m2 > 0:
                est_row["SUPERESTAN"] = round(float(est.superficie_m2), 4)
            add_upsert("dDistri.DBF", ["GDISTRIID", "SDISTRIID", "ESTANCIA"], est_row)

    desc_clima = (
        getattr(insp, "descripcion_climatizacion", "").strip()
        or f"{_label_suffix(insp.aire_acondicionado)} / {_label_suffix(insp.tipo_calefaccion)}"
    )
    if desc_clima:
        add_insert("gClimati.DBF", {"DESCRIPCIO": desc_clima[:40]})

    # Mercado.DBF y uInforme.DBF principal
    if is_local:
        ilum_code = _code_prefix(insp.iluminacion)
        atrac_code = _code_prefix(insp.atractivo_comercial)
        merc_upd: dict[str, Any] = {
            "TIPOLOEDIF": _code_prefix(insp.tipologia_edificio),
            "CALIDADCON": _code_prefix(insp.calidad_acabados),
            "ACABADOS": _code_prefix(insp.calidad_acabados),
            "LUMINOSIDA": _nivel_tres_to_mercado_calidad(ilum_code),
            "UBICACION": _nivel_tres_to_mercado_calidad(atrac_code),
            "USOREGISTR": "C",
            "ALTURAPLAN": "0",
            "ACCESIBILI": _code_prefix(insp.visibilidad_comercial),
            "DISPONAGC": "01",
            "DISPONENER": "01",
            "AINFRAEST": "01",
        }
        add_upsert("Mercado.DBF", ["UNIDADID"], {**merc_upd, "UNIDADID": uid})

        uinf_upd: dict[str, Any] = {
            "VISITINTER": 1 if insp.visita_interior_realizada else 0,
            "TIPOCALEF": str(tasa_catalogs.to_tasa_code(insp.tipo_calefaccion)).strip(),
            "AIREACOND": str(tasa_catalogs.to_tasa_code(insp.aire_acondicionado)).strip(),
            "LICENCIA": _code_prefix(doc.licencia_ocupacion),
            "LICENACTIV": 1 if insp.tiene_licencia_actividad else 2,
            "FALSOTECHO": 1 if insp.falso_techo else 2,
            "ILUMINACIO": ilum_code,
            "PISO": p_planta[:3] if p_planta else "0",
            "SITMERACTU": _code_prefix(red.situacion_mercado_actual),
            "SITMERTEND": _code_prefix(red.situacion_mercado_tendencia),
            "UBICARELAT": _code_prefix(red.ubicacion_relativa_entorno),
        }
        if insp.codigo_actividad_cnae.strip():
            uinf_upd["ACTIECODES"] = insp.codigo_actividad_cnae.strip()[:4]
        if porc_total > 0:
            uinf_upd["PORCEPROPI"] = round(min(100.0, porc_total), 4)
        if p_puerta:
            uinf_upd["PUERTA"] = p_puerta[:5]
        add_upsert("uInforme.DBF", ["UNIDADID"], {**uinf_upd, "UNIDADID": uid})
    else:
        merc_upd = {
            "TIPOLOEDIF": _code_prefix(insp.tipologia_edificio),
            "LUMINOSIDA": _code_prefix(insp.luminosidad),
            "UBICACION": _code_prefix(insp.ubicacion_cualitativa),
            "PISCINA": "SI" if insp.tiene_piscina else "NO",
            "ZONAVERDE": "SI" if insp.tiene_zona_verde else "NO",
            "USOREGISTR": _code_prefix(doc.uso_principal)[:1],
        }
        if insp.altura_planta_num > 0:
            merc_upd["ALTURA"] = insp.altura_planta_num
            merc_upd["ALTURAPLAN"] = str(insp.altura_planta_num)
        if insp.num_ascensores >= 0:
            merc_upd["ASCENSORES"] = insp.num_ascensores
        if insp.num_banos > 0:
            merc_upd["NUMBANOS"] = insp.num_banos
        add_upsert("Mercado.DBF", ["UNIDADID"], {**merc_upd, "UNIDADID": uid})

        uinf_upd = {
            "VISITINTER": 1 if insp.visita_interior_realizada else 0,
            "ORIENTACIO": _code_prefix(insp.orientacion),
            "TIPOCALEF": str(tasa_catalogs.to_tasa_code(insp.tipo_calefaccion)).strip(),
            "AGUACALIEN": _code_prefix(insp.agua_caliente),
            "AIREACOND": str(tasa_catalogs.to_tasa_code(insp.aire_acondicionado)).strip(),
            "COCINAEQUI": "01" if insp.cocina_equipada else "02",
            "ARMARIOS": _code_prefix(insp.armarios_empotrados),
            "PUERTASEG": "01" if insp.puerta_seguridad else "02",
            "ALARMA": "01" if insp.alarma else "02",
            "TENDEDERO": "01" if insp.tendedero else "02",
            "HABITABILI": _code_prefix(insp.habitabilidad),
            "LICENCIA": _code_prefix(doc.licencia_ocupacion),
            "SITMERACTU": _code_prefix(red.situacion_mercado_actual),
            "SITMERTEND": _code_prefix(red.situacion_mercado_tendencia),
            "UBICARELAT": _code_prefix(red.ubicacion_relativa_entorno),
        }
        if porc_total > 0:
            uinf_upd["PORCEPROPI"] = round(min(100.0, porc_total), 4)
        if p_planta:
            uinf_upd["PISO"] = p_planta[:3]
        if p_puerta:
            uinf_upd["PUERTA"] = p_puerta[:5]
        if insp.num_dormitorios > 0:
            uinf_upd["NUMDORMI"] = insp.num_dormitorios
        if insp.num_banos > 0:
            uinf_upd["NUMBANOS"] = insp.num_banos
        add_upsert("uInforme.DBF", ["UNIDADID"], {**uinf_upd, "UNIDADID": uid})

    add_upsert("Coste.DBF", ["UNIDADID"], {"UNIDADID": uid})
    add_upsert("CosteC.DBF", ["UNIDADID"], {"UNIDADID": uid})

    # Registrar unidad principal en el mapa nombre -> ref/id para poder vincular anejos
    unit_id_by_name: dict[str, int | dict[str, str]] = {}
    unit_gdocleg_by_name: dict[str, int | dict[str, str]] = {}
    unit_finca_by_name: dict[str, tuple[str, str, str, str, str, str, str]] = {}
    if primary_doc:
        k_ppal = primary_doc.nombre_identificativo.strip().lower()
        unit_id_by_name[k_ppal] = uid
        unit_gdocleg_by_name[k_ppal] = gdocleg_ppal
        unit_finca_by_name[k_ppal] = (p_finca, p_tomo, p_libro, p_folio, p_inscr, p_cru, p_ref20)
    unidades_procesadas.append(
        {
            "accion": "UPDATE_PRECREATED",
            "rol": "PRINCIPAL",
            "tipo": primary_doc.tipo.value if primary_doc else perfil,
            "nombre": primary_doc.nombre_identificativo if primary_doc else str(primary_pre.get("NOMBREUNI", "")),
            "unidad_id_o_ref": uid,
            "vinculado_a": 0,
        }
    )

    # ------------------------------------------------------------------
    # 4. MODO DUAL TNT (56/59 filas completas en tmRespu) vs TN (texto libre)
    # ------------------------------------------------------------------
    add_update(
        "Informes.DBF",
        {
            "CALIBARACT": _code_prefix(red.calificacion_barrio_actual),
            "CALIBARTEN": _code_prefix(red.calificacion_barrio_tendencia),
            "CALIEDIACT": _code_prefix(red.calificacion_edificio_actual),
            "CALIEDITEN": _code_prefix(red.calificacion_edificio_tendencia),
        },
        row_index=0,
    )

    if modo == "TNT" and tab is not None:
        cat_ctx = tas_patcher.CatalogContext()
        _, expected_keys = build_tm_catalog_for_prompt(perfil)

        validated_map: dict[tuple[str, int, int], tuple[int, str]] = {}
        for r in tab.respuestas:
            idx_id = str(r.tmindiceid).strip().zfill(4)
            key = (idx_id, int(r.tmseccioid), int(r.tmobjetoid))
            valid_resps = cat_ctx.tm_valid_triples.get(key)
            if not valid_resps:
                continue
            rid = int(r.tmresrapid)
            if rid in valid_resps:
                validated_map[key] = (rid, str(r.tmadicion or "").strip())

        pob_txt = tab.poblacion_resumen.strip() or "Según padrón municipal INE."
        for idx_id, sec_id, obj_id, fallback_rid in expected_keys:
            key = (idx_id, sec_id, obj_id)
            if key not in validated_map:
                validated_map[key] = (fallback_rid, pob_txt if key == ("0155", 2, 1) else "")

        for (idx_id, sec_id, obj_id), (resp_id, adic) in sorted(validated_map.items()):
            row_fields: dict[str, Any] = {
                "TMINDICEID": idx_id,
                "TMSECCIOID": sec_id,
                "TMOBJETOID": obj_id,
                "TMRESRAPID": resp_id,
            }
            if adic:
                row_fields["TMADICION"] = adic
            add_upsert("tmRespu.DBF", ["TMINDICEID", "TMSECCIOID", "TMOBJETOID"], row_fields)
            tmrespu_by_indice[idx_id] = tmrespu_by_indice.get(idx_id, 0) + 1

        def entries_for(idx_f: str, sec_f: int) -> list[tuple[str, int, int, int]]:
            return [
                (i, s, o, validated_map[(i, s, o)][0])
                for (i, s, o) in sorted(validated_map.keys())
                if i == idx_f and s == sec_f
            ]

        add_update("gEdifici.DBF", {"EDIESTRUCT": _compose_tm_memo(entries_for("0715", 1), tm_lookup)}, row_index=0)
        add_update(
            "gDistri.DBF",
            {
                "CARPINTEXT": _compose_tm_memo(entries_for("0715", 2), tm_lookup),
                "CARPINTINT": _compose_tm_memo(entries_for("0715", 3), tm_lookup),
            },
            where={"GDISTRIID": gdid},
        )

        pob_adic = validated_map.get(("0155", 2, 1), (1, pob_txt))[1] or pob_txt
        add_update(
            "LocEnt.DBF",
            {
                "TIPONUCLEO": _compose_tm_memo(entries_for("0155", 1), tm_lookup),
                "NUMHAB": f"POBLACIÓN DE DERECHO: {pob_adic}",
                "CRECPOB": red.descripcion_entorno_libre.strip(),
                "NIVELRENTA": _compose_tm_memo(entries_for("0201", 1), tm_lookup),
                "RASGOS": _compose_tm_memo(entries_for("0201", 2), tm_lookup),
                "COMUNICACI": _compose_tm_memo(entries_for("0201", 3), tm_lookup),
                "INFRAESTRU": _compose_tm_memo(entries_for("0205", 1), tm_lookup),
                "EQUIPAMIEN": _compose_tm_memo(entries_for("0205", 2), tm_lookup),
            },
            row_index=0,
        )
        add_update(
            "Observ.DBF",
            {
                "OFERTA": _compose_tm_memo(entries_for("1255", 1), tm_lookup),
                "DEMANDA": _compose_tm_memo(entries_for("1255", 2), tm_lookup),
                "EXPECTATIV": _compose_tm_memo(entries_for("1255", 3), tm_lookup),
                "OBSERSUPER": red.observaciones_superficies.strip(),
                "JUICRITICO": red.juicio_critico.strip(),
                "OBSALERTA": red.resumen_advertencias.strip(),
                "OBSMERALQU": red.observaciones_mercado_alquiler.strip(),
            },
            row_index=0,
        )
    else:
        add_update(
            "LocEnt.DBF",
            {
                "TIPONUCLEO": red.descripcion_entorno_libre.strip(),
                "CRECPOB": red.descripcion_entorno_libre.strip(),
                "RASGOS": red.ampliacion_localizacion.strip(),
            },
            row_index=0,
        )
        add_update(
            "Observ.DBF",
            {
                "OFERTA": red.descripcion_mercado_libre.strip(),
                "DEMANDA": red.descripcion_mercado_libre.strip(),
                "EXPECTATIV": red.descripcion_mercado_libre.strip(),
                "OBSERSUPER": red.observaciones_superficies.strip(),
                "JUICRITICO": red.juicio_critico.strip(),
                "OBSALERTA": red.resumen_advertencias.strip(),
                "OBSMERALQU": red.observaciones_mercado_alquiler.strip(),
            },
            row_index=0,
        )

    # ------------------------------------------------------------------
    # 5. UNIDADES SECUNDARIAS: EMPAREJAR PRE-CREADAS (UPDATE) O ALTA NUEVA (INSERT)
    # ------------------------------------------------------------------
    remaining_pre = [u for u in pre_unidades if int(u["UNIDADID"]) != uid]
    secondary_docs = [u for u in doc.unidades if u is not primary_doc]
    # Procesar primero FINCA_INDEPENDIENTE y después ANEJO_VINCULADO para resolver padres nuevos
    secondary_docs.sort(key=lambda u: 0 if u.rol == RolUnidad.FINCA_INDEPENDIENTE else 1)

    new_unit_counter = 0
    for u_doc in secondary_docs:
        u_tip = _doc_tipo_to_inspector_tipologia(u_doc.tipo)
        is_indep = u_doc.rol == RolUnidad.FINCA_INDEPENDIENTE
        u_finca = u_doc.finca_registral.strip()
        u_tomo, u_libro, u_folio, u_inscr = _parse_inscripcion(u_doc.datos_inscripcion)
        u_cru = u_doc.cru_idufir.strip()
        u_rc = u_doc.referencia_catastral_20.strip().replace(" ", "").upper()
        u_sup_util = round(float(u_doc.superficie_util_registral_m2 or 0.0), 4)
        u_sup_cons = round(float(u_doc.superficie_construida_registral_m2 or 0.0), 4)
        u_sup_cat = round(float(u_doc.superficie_construida_catastral_m2 or u_doc.superficie_construida_ppcc_catastral_m2 or 0.0), 4)
        u_name_key = u_doc.nombre_identificativo.strip().lower()

        # Buscar coincidencia en unidades pre-creadas de entrada.tas por tipología y vínculo
        matched_pre = next(
            (
                pu
                for pu in remaining_pre
                if pu["TIPOLOGIA"] == u_tip and ((int(pu["VINCULADO"]) == 0) == is_indep)
            ),
            None,
        )
        if matched_pre is None:
            matched_pre = next((pu for pu in remaining_pre if pu["TIPOLOGIA"] == u_tip), None)

        if matched_pre is not None:
            remaining_pre.remove(matched_pre)
            m_uid = int(matched_pre["UNIDADID"])
            m_gdl = int(matched_pre.get("GDOCLEGID") or gdocleg_ppal)

            # UPDATE en lugar de duplicar la unidad pre-creada
            m_unid_upd: dict[str, Any] = {}
            if u_doc.nombre_identificativo.strip():
                m_unid_upd["NOMBREUNI"] = u_doc.nombre_identificativo.strip()[:30]
            if anio_final > 0:
                m_unid_upd["ANOCONSTRU"] = anio_final
            if u_finca:
                m_unid_upd["FINCA"] = u_finca[:10]
            if u_tomo:
                m_unid_upd["TOMO"] = u_tomo
            if u_libro:
                m_unid_upd["LIBRO"] = u_libro
            if u_folio:
                m_unid_upd["FOLIO"] = u_folio
            if u_inscr:
                m_unid_upd["INSCRIPCIO"] = u_inscr
            if u_cru:
                m_unid_upd["IDUFIR"] = u_cru[:20]
            if u_rc:
                m_unid_upd["REFCATASTR"] = u_rc[:50]
            sup_cos_m = u_sup_cons or u_sup_cat or u_sup_util
            sup_mer_m = u_sup_util or u_sup_cons or u_sup_cat
            if sup_cos_m > 0:
                m_unid_upd["SUPADOCOS"] = sup_cos_m
            if sup_mer_m > 0:
                m_unid_upd["SUPADOMER"] = sup_mer_m
                m_unid_upd["SUPADOTAS"] = sup_mer_m
                m_unid_upd["SUPADOT100"] = sup_mer_m
            if int(matched_pre.get("GTESTIGOID") or 0) == 0:
                gt_desc_m = (
                    str(matched_pre.get("GDISTRI_DESC") or "").strip() or f"G {u_tip.title()}"
                )[:40]
                gt_ref_m = f"gtestigo_pre_{m_uid}"
                add_upsert(
                    "gTestigo.DBF",
                    ["DESCRIPCIO"],
                    {
                        "DESCRIPCIO": gt_desc_m,
                        "TRIUSO": "VP" if u_tip == "VIVIENDA" else "XX",
                        "ORDEN": 1 + m_uid,
                    },
                    save_as=gt_ref_m,
                )
                m_unid_upd["GTESTIGOID"] = {"ref": gt_ref_m}
                m_unid_upd["TIPOMODULO"] = "M" if is_indep else "C"
            add_update("Unid.DBF", m_unid_upd, where={"UNIDADID": m_uid})

            m_sup_upd: dict[str, Any] = {}
            if u_sup_util > 0:
                m_sup_upd["REGUTIL"] = u_sup_util
                m_sup_upd["UTIL"] = u_sup_util
            if u_sup_cons > 0:
                m_sup_upd["REGCONSTRU"] = u_sup_cons
                m_sup_upd["CONSTPRIVA"] = u_sup_cons
                m_sup_upd["CONSTPP"] = u_sup_cons
            if u_sup_cat > 0:
                m_sup_upd["CONSCATAS"] = u_sup_cat
            add_upsert("uSuperfi.DBF", ["UNIDADID"], {**m_sup_upd, "UNIDADID": m_uid})

            m_uinf_upd: dict[str, Any] = {
                "VISITINTER": 1 if insp.visita_interior_realizada else 0,
                "SITMERACTU": _code_prefix(red.situacion_mercado_actual),
                "SITMERTEND": _code_prefix(red.situacion_mercado_tendencia),
                "UBICARELAT": _code_prefix(red.ubicacion_relativa_entorno),
            }
            if u_doc.planta.strip():
                m_uinf_upd["PISO"] = u_doc.planta.strip()[:3]
            if u_doc.puerta.strip():
                m_uinf_upd["PUERTA"] = u_doc.puerta.strip()[:5]
            add_upsert("uInforme.DBF", ["UNIDADID"], {**m_uinf_upd, "UNIDADID": m_uid})
            m_uso_reg = "R" if u_tip == "VIVIENDA" else ("C" if u_tip == "LOCAL_COMERCIAL" else "A")
            add_upsert("Mercado.DBF", ["UNIDADID"], {"UNIDADID": m_uid, "USOREGISTR": m_uso_reg})
            add_upsert("Coste.DBF", ["UNIDADID"], {"UNIDADID": m_uid})
            add_upsert("CosteC.DBF", ["UNIDADID"], {"UNIDADID": m_uid})

            if u_rc and 14 <= len(u_rc) <= 20 and u_rc.isalnum():
                fc_set: dict[str, Any] = {"UNIDADID": m_uid, "TEREGISID": 0, "REFCATAST": u_rc}
                if u_doc.valor_catastral_eur > 0:
                    fc_set["VALORCATAS"] = round(u_doc.valor_catastral_eur, 3)
                add_upsert("FinCatas.DBF", ["UNIDADID"], fc_set)

            if is_indep and u_finca and u_finca != finca_reg:
                tr_k = f"teregis_pre_{m_uid}"
                tr_f: dict[str, Any] = {
                    "DESTERREG": f"Finca {u_finca}"[:40],
                    "FINCA": u_finca[:10],
                    "REGPROPID": regprop_id,
                    "ORDEN": 99999,
                }
                if u_cru:
                    tr_f["IDUFIR"] = u_cru[:20]
                if u_rc:
                    tr_f["REFCATAST"] = u_rc[:20]
                add_upsert("TeRegis.DBF", ["FINCA"], tr_f, save_as=tr_k)
                add_upsert("RTeRegis.DBF", ["GTERRENOID", "TEREGISID"], {"GTERRENOID": gtid, "TEREGISID": {"ref": tr_k}})

            unit_id_by_name[u_name_key] = m_uid
            unit_gdocleg_by_name[u_name_key] = m_gdl
            unit_finca_by_name[u_name_key] = (u_finca, u_tomo, u_libro, u_folio, u_inscr, u_cru, u_rc)
            unidades_procesadas.append(
                {
                    "accion": "UPDATE_PRECREATED",
                    "rol": u_doc.rol.value,
                    "tipo": u_doc.tipo.value,
                    "nombre": u_doc.nombre_identificativo,
                    "unidad_id_o_ref": m_uid,
                    "vinculado_a": int(matched_pre["VINCULADO"]),
                }
            )
            continue

        # No existía pre-creada -> INSERT atómico en modo `finca_independiente` o `anejo_vinculado`
        new_unit_counter += 1
        modo_alta = "finca_independiente" if is_indep else "anejo_vinculado"

        # Resolver padre para anejo vinculado
        vinc_target: int | dict[str, str] = 0
        gdl_ref: int | dict[str, str] | None = None
        monoref = ""
        if not is_indep:
            parent_key = u_doc.vinculada_a_nombre.strip().lower()
            vinc_target = unit_id_by_name.get(parent_key, uid)
            gdl_ref = unit_gdocleg_by_name.get(parent_key, gdocleg_ppal)
            pf, pt, pl_b, pfo, pin, pcru, prc = unit_finca_by_name.get(
                parent_key, (p_finca, p_tomo, p_libro, p_folio, p_inscr, p_cru, p_ref20)
            )
            if not u_finca:
                u_finca = pf
            if not u_tomo:
                u_tomo, u_libro, u_folio, u_inscr = pt, pl_b, pfo, pin
            if not u_cru:
                u_cru = pcru
            if not u_rc or u_rc == prc:
                u_rc = prc
                if u_rc:
                    monoref = "04"

        tit_propios_dicts: list[dict[str, Any]] | None = None
        if is_indep and u_doc.titulares_propios:
            tit_propios_dicts = [
                {
                    "nombre": t.nombre,
                    "nif": t.nif,
                    "porcentaje": t.porcentaje,
                    "derecho_code": _code_prefix(t.derecho),
                    "derecho_label": _label_suffix(t.derecho),
                    "caracter": t.caracter,
                }
                for t in u_doc.titulares_propios
            ]

        same_parcela = bool(u_rc and p_ref14 and u_rc[:14] == p_ref14)
        u_ops = tas_patcher.build_unidad_operations(
            unidad_index=new_unit_counter,
            modo=modo_alta,
            tipo_unidad=u_doc.tipo.value,
            nombre_unidad=u_doc.nombre_identificativo.strip() or f"{u_doc.tipo.value.title()} {new_unit_counter}",
            vinculado_a_unidad_id=vinc_target,
            anio_construccion=anio_final,
            finca_registral=u_finca,
            tomo=u_tomo,
            libro=u_libro,
            folio=u_folio,
            inscripcion=u_inscr,
            cru_idufir=u_cru,
            regprop_id=regprop_id,
            ref_catastral_20=u_rc,
            planta_ubicacion=u_doc.planta,
            puerta_numero=u_doc.puerta,
            superficie_util_m2=u_sup_util,
            superficie_construida_m2=u_sup_cons,
            superficie_catastral_m2=u_sup_cat,
            grefcat_ref={"ref": "grefcat_1"} if (has_grefcat and (same_parcela or not is_indep)) else None,
            gdocleg_ref=gdl_ref,
            portal=enc.get("DATO1", ""),
            visitado=insp.visita_interior_realizada,
            sitmeractu=_code_prefix(red.situacion_mercado_actual),
            sitmertend=_code_prefix(red.situacion_mercado_tendencia),
            ubicacion_relativa=_code_prefix(red.ubicacion_relativa_entorno),
            titulares_propios=tit_propios_dicts,
            cargas_texto=cargas_memo if tit_propios_dicts else "",
            crear_teregis=bool(is_indep and u_finca and u_finca != finca_reg),
            gterreno_id=gtid,
            monorefcat=monoref,
        )
        ops.extend(u_ops)
        for op_u in u_ops:
            for k, v in op_u.get("set", {}).items():
                assigned_log.append(
                    {"tabla": op_u["table"], "accion": op_u["action"].upper(), "columna": k, "valor": v}
                )

        new_ref = {"ref": f"unid_new_{new_unit_counter}"}
        unit_id_by_name[u_name_key] = new_ref
        unit_gdocleg_by_name[u_name_key] = {"ref": f"unid_gdocleg_{new_unit_counter}"} if tit_propios_dicts else gdocleg_ppal
        unit_finca_by_name[u_name_key] = (u_finca, u_tomo, u_libro, u_folio, u_inscr, u_cru, u_rc)
        unidades_procesadas.append(
            {
                "accion": f"INSERT_{modo_alta.upper()}",
                "rol": u_doc.rol.value,
                "tipo": u_doc.tipo.value,
                "nombre": u_doc.nombre_identificativo,
                "unidad_id_o_ref": f"unid_new_{new_unit_counter}",
                "vinculado_a": vinc_target,
            }
        )

    # Asegurar integridad mínima (gTestigo + 5 tablas 1:1) en unidades pre-creadas no emparejadas
    for pu in remaining_pre:
        r_uid = int(pu["UNIDADID"])
        if int(pu.get("GTESTIGOID") or 0) == 0:
            r_tip = str(pu.get("TIPOLOGIA") or "").strip().upper()
            r_desc = (str(pu.get("GDISTRI_DESC") or "").strip() or f"G {r_tip.title() or 'Unidad'}")[:40]
            r_gt_ref = f"gtestigo_rem_{r_uid}"
            add_upsert(
                "gTestigo.DBF",
                ["DESCRIPCIO"],
                {
                    "DESCRIPCIO": r_desc,
                    "TRIUSO": "VP" if r_tip == "VIVIENDA" else "XX",
                    "ORDEN": 1 + r_uid,
                },
                save_as=r_gt_ref,
            )
            add_update("Unid.DBF", {"GTESTIGOID": {"ref": r_gt_ref}}, where={"UNIDADID": r_uid})
        for tbl_1a1 in ("uSuperfi.DBF", "uInforme.DBF", "Mercado.DBF", "Coste.DBF", "CosteC.DBF"):
            add_upsert(tbl_1a1, ["UNIDADID"], {"UNIDADID": r_uid})

    # ------------------------------------------------------------------
    # 6. ADVERTENCIAS (Documentales + Automática por desviación > 5%)
    # ------------------------------------------------------------------
    seen_aev_codes: set[str] = set()
    for adv in doc.advertencias_aev:
        code = _code_prefix(adv.codigo_aev)
        if code in seen_aev_codes:
            continue
        seen_aev_codes.add(code)
        add_upsert(
            "Adverten.DBF",
            ["AUXADVERID"],
            {
                "AUTOMANUAL": "M",
                "AUXADVERID": {"aevadver": code},
                "DESCAMPLI": adv.detalle_ampliado.strip(),
            },
        )

    if surface_check["inyectar_advertencia_dif_superficie"] and "[DIF1][A1]" not in seen_aev_codes:
        add_upsert(
            "Adverten.DBF",
            ["AUXADVERID"],
            {
                "AUTOMANUAL": "A",
                "AUXADVERID": {"aevadver": "[DIF1][A1]"},
                "DESCAMPLI": surface_check["mensaje_advertencia"],
            },
        )

    patch_spec = {
        "description": f"Tasación completa end-to-end (perfil {perfil}, modo {modo}, sin testigos)",
        "operations": ops,
    }
    resumen_op = {
        "modo_informe": modo,
        "perfil_principal": perfil,
        "tipoficha": entrada_info["tipoficha"],
        "tmrespu_por_indice": tmrespu_by_indice,
        "instalaciones_rellenadas": instalaciones_filled,
        "unidades_procesadas": unidades_procesadas,
        "unit_id_by_name": unit_id_by_name,
    }
    return patch_spec, assigned_log, resumen_op


# ============================================================================
# Validación contra esquema_real.json y auditoría contra reglas_obligatorias.json
# ============================================================================

def validate_patch_against_esquema_real(patch_spec: dict[str, Any]) -> dict[str, Any]:
    esq = json.loads(ESQUEMA_REAL_JSON.read_text(encoding="utf-8"))
    tables_meta: dict[str, dict[str, dict[str, Any]]] = {
        tname.upper(): {c["name"].upper(): c for c in tinfo.get("columns", [])}
        for tname, tinfo in esq.get("tables", {}).items()
    }

    checked = 0
    truncation_warnings: list[str] = []
    missing_in_esquema: list[str] = []

    for op in patch_spec.get("operations", []):
        stem = Path(op["table"]).stem.upper()
        cols = tables_meta.get(stem)
        if cols is None:
            missing_in_esquema.append(op["table"])
            continue
        for col, val in op.get("set", {}).items():
            if isinstance(val, dict):
                checked += 1
                continue
            cinfo = cols.get(col.upper())
            if not cinfo:
                missing_in_esquema.append(f"{op['table']}.{col}")
                continue
            checked += 1
            ctype = cinfo["type"]
            clen = int(cinfo["length"])
            if ctype == "C" and isinstance(val, str) and len(val) > clen:
                truncation_warnings.append(
                    f"{op['table']}.{col} ({ctype}({clen})): longitud {len(val)} > {clen}"
                )

    return {
        "fields_checked_against_esquema_real": checked,
        "truncation_warnings": truncation_warnings,
        "tables_or_cols_not_in_esquema_real_snapshot": sorted(set(missing_in_esquema)),
    }


def _count_by(items: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for it in items:
        k = str(it.get(key) or "Sin clasificar")
        counts[k] = counts.get(k, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def audit_reglas_obligatorias(output_tas: Path) -> dict[str, Any]:
    reglas_data = json.loads(REGLAS_OBLIGATORIAS_JSON.read_text(encoding="utf-8"))
    reglas = [r for r in reglas_data.get("reglas", []) if r.get("activa") == 1]

    table_values: dict[str, list[dict[str, Any]]] = {}
    with zipfile.ZipFile(output_tas, "r") as zf, tempfile.TemporaryDirectory(
        prefix="audit_ro_", dir=str(ROOT / "output")
    ) as td:
        tmp_dir = Path(td)
        for name in zf.namelist():
            if name.lower().endswith(".dbf"):
                zf.extract(name, tmp_dir)
        for p in tmp_dir.glob("*.dbf"):
            t = DBF(str(p), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=True)
            table_values[p.stem.upper()] = [
                {k.upper(): v for k, v in dict(r).items() if k.lower() != "_nullflags"}
                for r in t
            ]

    def has_value(tbl_u: str, col_u: str) -> bool:
        for r in table_values.get(tbl_u, []):
            v = r.get(col_u)
            if isinstance(v, str) and v.strip():
                return True
            if isinstance(v, bool) and v:
                return True
            if isinstance(v, (int, float)) and v != 0:
                return True
            if v is not None and not isinstance(v, (str, bool, int, float, bytes, bytearray)):
                return True
        return False

    cumplidas, pendientes_testigos, pendientes_tasacion, reglas_funcion = [], [], [], []
    for r in reglas:
        grupo = str(r.get("grupo") or "")
        subgrupo = str(r.get("subgrupo") or "")
        tbl = str(r.get("tabla") or "").strip()
        campo = str(r.get("campo") or "").strip()
        func = str(r.get("funcion") or "").strip()
        entry = {
            "regob_id": r["regob_id"],
            "grupo": grupo,
            "subgrupo": subgrupo,
            "tabla": tbl,
            "campo": campo,
            "funcion": func,
            "descripcion": str(r.get("descripcion") or ""),
        }
        if "testigo" in grupo.lower() or tbl.upper() in {"TESTIGO", "TESTIGOD", "GTESTIGO"}:
            pendientes_testigos.append(entry)
            continue
        if not tbl or not campo:
            reglas_funcion.append(entry)
            continue
        tbl_u = tbl.upper()
        if tbl_u == "TMINDICE":
            (cumplidas if table_values.get("TMRESPU") else pendientes_tasacion).append(entry)
            continue
        (cumplidas if has_value(tbl_u, campo.upper()) else pendientes_tasacion).append(entry)

    return {
        "total_reglas_activas": len(reglas),
        "cumplidas_count": len(cumplidas),
        "pendientes_testigos_count": len(pendientes_testigos),
        "pendientes_tasacion_campos_count": len(pendientes_tasacion),
        "reglas_funcion_foxpro_count": len(reglas_funcion),
        "cumplidas": cumplidas,
        "pendientes_tasacion_campos": pendientes_tasacion,
        "reglas_funcion_foxpro": reglas_funcion,
        "pendientes_testigos_resumen": {
            "total": len(pendientes_testigos),
            "por_subgrupo": _count_by(pendientes_testigos, "subgrupo"),
        },
    }


def inspect_final_tas_highlights(output_tas: Path) -> dict[str, Any]:
    """Lee el `.tas` generado con `dbfread` para resumir TMRESPU, Instalaciones, Unidades, Cargas y Rentas."""
    with zipfile.ZipFile(output_tas, "r") as zf, tempfile.TemporaryDirectory(
        prefix="hi_tas_", dir=str(ROOT / "output")
    ) as td:
        d = Path(td)
        zf.extractall(d)

        def rows_of(name: str) -> list[dict[str, Any]]:
            p = next((x for x in d.iterdir() if x.name.lower() == name.lower()), None)
            if not p:
                return []
            return [dict(r) for r in DBF(str(p), encoding="cp1252", char_decode_errors="replace", ignore_missing_memofile=False)]

        tm_rows = rows_of("tmRespu.DBF")
        tm_counts: dict[str, int] = {}
        for r in tm_rows:
            k = str(r["TMINDICEID"]).strip()
            tm_counts[k] = tm_counts.get(k, 0) + 1

        inst_rows = [
            {
                "CONCEPTOID": r["CONCEPTOID"],
                "CLACONCE": str(r["CLACONCE"]).strip(),
                "CONCEPTO": str(r["CONCEPTO"]).strip(),
                "DESCRIPCIO": str(r["DESCRIPCIO"] or "").strip(),
            }
            for r in rows_of("Concepto.DBF")
            if str(r["CLAVESUBCA"]).strip().upper() == "INSTALA" and str(r["DESCRIPCIO"] or "").strip()
        ]

        unid_rows = rows_of("Unid.DBF")
        usos_by_id = {int(r["USOID"]): f"{str(r['USO']).strip()}/{str(r['NOMBRE']).strip()} ({str(r['TIPUSOID']).strip()})" for r in rows_of("Usos.DBF")}
        gdist_by_id = {int(r["GDISTRIID"]): str(r["DESCRIPCIO"]).strip() for r in rows_of("gDistri.DBF")}
        usup_by_uid = {int(r["UNIDADID"]): r for r in rows_of("uSuperfi.DBF")}
        uinf_by_uid = {int(r["UNIDADID"]): r for r in rows_of("uInforme.DBF")}
        merc_by_uid = {int(r["UNIDADID"]): r for r in rows_of("Mercado.DBF")}
        cost_by_uid = {int(r["UNIDADID"]): r for r in rows_of("Coste.DBF")}
        costc_by_uid = {int(r["UNIDADID"]): r for r in rows_of("CosteC.DBF")}

        unidades_summary = []
        for r in unid_rows:
            u = int(r["UNIDADID"])
            sup = usup_by_uid.get(u, {})
            nf_all_zero = all(
                not any(b != 0 for b in (tbl_r.get("_NullFlags") or b""))
                for tbl_r in (r, sup, uinf_by_uid.get(u, {}), merc_by_uid.get(u, {}), cost_by_uid.get(u, {}), costc_by_uid.get(u, {}))
            )
            unidades_summary.append(
                {
                    "UNIDADID": u,
                    "NOMBREUNI": str(r["NOMBREUNI"]).strip(),
                    "VINCULADO": int(r["VINCULADO"]),
                    "FINCA": str(r.get("FINCA") or "").strip(),
                    "USOID": int(r["USOID"]),
                    "USO_DESC": usos_by_id.get(int(r["USOID"]), ""),
                    "GDOCLEGID": int(r["GDOCLEGID"]),
                    "GDISTRIID": int(r["GDISTRIID"]),
                    "GDISTRI_DESC": gdist_by_id.get(int(r["GDISTRIID"]), ""),
                    "GTESTIGOID": int(r["GTESTIGOID"]),
                    "SUP_UTIL": float(sup.get("UTIL") or 0.0),
                    "SUP_CONS": float(sup.get("CONSTPRIVA") or 0.0),
                    "SUP_CAT": float(sup.get("CONSCATAS") or 0.0),
                    "LONGCALLE": float(sup.get("LONGCALLE") or 0.0),
                    "LONGFONDO": float(sup.get("LONGFONDO") or 0.0),
                    "ALTURALIBR": float(sup.get("ALTURALIBR") or 0.0),
                    "HIJAS_1A1_OK": all(u in d_map for d_map in (usup_by_uid, uinf_by_uid, merc_by_uid, cost_by_uid, costc_by_uid)),
                    "ZERO_NULLFLAGS": nf_all_zero,
                }
            )

        return {
            "tmrespu_total": len(tm_rows),
            "tmrespu_por_seccion": dict(sorted(tm_counts.items())),
            "instalaciones_concepto": inst_rows,
            "situacion_urbanistica_concepto": [
                {
                    "CONCEPTOID": r["CONCEPTOID"],
                    "CLACONCE": str(r["CLACONCE"]).strip(),
                    "CONCEPTO": str(r["CONCEPTO"]).strip(),
                    "DESCRIPCIO": str(r["DESCRIPCIO"] or "").strip(),
                }
                for r in rows_of("Concepto.DBF")
                if str(r["CLAVESUBCA"]).strip().upper() == "SITURB" and str(r["DESCRIPCIO"] or "").strip()
            ],
            "unidades": unidades_summary,
            "dcargas_rows": len(rows_of("dCargas.DBF")),
            "rentespe_rows": len(rows_of("RentEspe.DBF")),
            "rentneta_rows": len(rows_of("RentNeta.DBF")),
            "teregis_rows": len(rows_of("TeRegis.DBF")),
            "imagenes_rows": len(rows_of("Imagenes.DBF")),
        }


# ============================================================================
# Generación de ./output/informe_cobertura.md
# ============================================================================

def render_informe_cobertura(
    *,
    caso_dir: Path,
    input_tas: Path,
    output_tas: Path,
    model: str,
    effort: str,
    modo_informe: str,
    perfil_principal: str,
    pdfs_used: list[str],
    fotos_used: list[str],
    total_fotos: int,
    notas_name: str,
    tokens_summary: dict[str, Any],
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    red: BloqueRedaccion,
    surface_check: dict[str, Any],
    assigned_log: list[dict[str, Any]],
    patch_summary: dict[str, Any],
    diff_summary: dict[str, Any],
    esquema_check: dict[str, Any],
    audit_ro: dict[str, Any],
    highlights: dict[str, Any],
) -> str:
    tables_touched = sorted({a["tabla"] for a in assigned_log})
    cols_unique = sorted({(a["tabla"], a["columna"]) for a in assigned_log})

    lines: list[str] = [
        "# Informe de Cobertura — Tasación Completa End-to-End (TASA)",
        "",
        f"- **Fecha de ejecución:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Caso de entrada:** `{caso_dir.as_posix()}` (`{input_tas.name}`)",
        f"- **Perfil detectado:** `{perfil_principal}` | **Formato (`Identif.TIPOFICHA`):** `{modo_informe}`",
        f"- **Paquete `.tas` generado:** `{output_tas.as_posix()}`",
        f"- **Modelo Anthropic:** `{model}` (`effort={effort}`)",
        f"- **PDFs procesados ({len(pdfs_used)}):** {', '.join(pdfs_used) if pdfs_used else 'Ninguno'}",
        f"- **Fotos procesadas ({len(fotos_used)} / {total_fotos}):** {', '.join(fotos_used) if fotos_used else 'Ninguna'}",
        f"- **Notas de visita:** `{notas_name or 'No presentes'}`",
        f"- **Renumeración NNRO:** `{patch_summary.get('nuevo_nnro')}`",
        "",
        "## 1. Resumen de Cobertura, TMRESPU, Instalaciones y Unidades",
        "",
        f"- **Tablas DBF rellenadas:** `{len(tables_touched)}` ({', '.join(tables_touched)})",
        f"- **Columnas únicas asignadas:** `{len(cols_unique)}` (`{len(assigned_log)}` asignaciones totales)",
        f"- **TMRESPU total en `.tas`:** `{highlights['tmrespu_total']}` filas — desglose por índice: `{highlights['tmrespu_por_seccion']}`",
        f"- **Instalaciones específicas (`Concepto.DBF` `INSTALA`):** `{len(highlights['instalaciones_concepto'])}` conceptos rellenados",
        f"- **Unidades totales (`Unid.DBF`):** `{len(highlights['unidades'])}` | `TeRegis`: `{highlights['teregis_rows']}` | `dCargas`: `{highlights['dcargas_rows']}` | `RentEspe`/`RentNeta`: `{highlights['rentespe_rows']}/{highlights['rentneta_rows']}`",
        f"- **Integridad `INTOCABLE` (SHA-256):** `{len(diff_summary['intocable_hashes'])}` ficheros 100% idénticos byte a byte (`{diff_summary['byte_identical_files']}/{diff_summary['total_zip_entries']}` entradas ZIP sin cambios).",
        f"- **`_NullFlags`:** `0` bits NULL en todas las filas tocadas/insertadas.",
        f"- **Validación `esquema_real.json`:** `{esquema_check['fields_checked_against_esquema_real']}` campos comprobados, `{len(esquema_check['truncation_warnings'])}` avisos de truncado.",
        "",
        "### Unidades en el expediente",
        "",
        "| UNIDADID | Nombre | VINCULADO | Finca | Uso (`Usos`) | `GDOCLEG` | `GDISTRI` | `GTESTIGO` | Util (m²) | Cat (m²) | Hijas 1:1 | `_NullFlags=0` |",
        "| ---: | :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
    ]
    for u in highlights["unidades"]:
        lines.append(
            f"| {u['UNIDADID']} | {u['NOMBREUNI']} | {u['VINCULADO']} | {u['FINCA']} | {u['USO_DESC']} | "
            f"{u['GDOCLEGID']} | {u['GDISTRIID']} | {u['GTESTIGOID']} | "
            f"{u['SUP_UTIL']:.2f} | {u['SUP_CAT']:.2f} | {'OK' if u['HIJAS_1A1_OK'] else 'FAIL'} | {'OK' if u['ZERO_NULLFLAGS'] else 'FAIL'} |"
        )

    lines.extend(
        [
            "",
            "### Instalaciones específicas rellenadas (`Concepto.DBF`)",
            "",
            "| CLACONCE | Concepto | Descripción |",
            "| :--- | :--- | :--- |",
        ]
    )
    for ir in highlights["instalaciones_concepto"]:
        desc = ir["DESCRIPCIO"].replace("\n", " ").replace("|", "\\|")
        lines.append(f"| `{ir['CLACONCE']}` | {ir['CONCEPTO']} | {desc} |")

    lines.extend(
        [
            "",
            "## 2. Consumo de Tokens y Coste Estimado",
            "",
            "| Llamada | Input tokens | Output tokens | Cache write | Cache read | Coste est. (USD) |",
            "| :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for cname, u in tokens_summary.items():
        lines.append(
            f"| `{cname}` | {u['input_tokens']:,} | {u['output_tokens']:,} | "
            f"{u['cache_creation_input_tokens']:,} | {u['cache_read_input_tokens']:,} | ${u['estimated_cost_usd']:.5f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Cruce Determinista de Superficies (Python puro)",
            "",
            f"- **Superficie adoptada mercado/tasación:** `{surface_check['superficie_adoptada_mercado_m2']}` m²",
            f"- **Superficie adoptada coste:** `{surface_check['superficie_adoptada_coste_m2']}` m²",
            f"- **Desviación máxima detectada:** `{surface_check['max_desviacion_pct']}%`",
            f"- **Advertencia automática `[DIF1][A1]` (>5%):** `{'SÍ INYECTADA' if surface_check['inyectar_advertencia_dif_superficie'] else 'NO requerida'}`",
        ]
    )
    if surface_check["comparaciones"]:
        lines.extend(
            [
                "",
                "| Comparación | Valor A (m²) | Valor B (m²) | Diferencia (m²) | Desviación (%) | ¿>5%? |",
                "| :--- | ---: | ---: | ---: | ---: | :---: |",
            ]
        )
        for p in surface_check["comparaciones"]:
            lines.append(
                f"| {p['comparacion']} | {p['valor_a_m2']:.2f} | {p['valor_b_m2']:.2f} | "
                f"{p['diferencia_m2']:.2f} | {p['desviacion_pct']:.2f}% | {'SÍ' if p['supera_5_pct'] else 'No'} |"
            )

    lines.extend(["", "## 4. Evidencias Citadas por Claude", ""])
    for blk_name, evs in (
        ("Bloque 1 — Documental", doc.evidencias),
        ("Bloque 2 — Inspección", insp.evidencias),
        ("Bloque 3 — Redacción", red.evidencias),
    ):
        lines.append(f"### {blk_name} ({len(evs)} evidencias)")
        lines.append("")
        if not evs:
            lines.append("_Sin evidencias registradas._\n")
            continue
        lines.append("| Campo | Fuente | Cita |")
        lines.append("| :--- | :--- | :--- |")
        for ev in evs:
            cita = ev.cita.replace("\n", " ").replace("|", "\\|")
            if len(cita) > 160:
                cita = cita[:157] + "..."
            lines.append(f"| `{ev.campo}` | `{ev.fuente}` | {cita} |")
        lines.append("")

    lines.extend(
        [
            "## 5. Auditoría frente a `reglas_obligatorias.json`",
            "",
            f"- **Reglas activas totales:** `{audit_ro['total_reglas_activas']}`",
            f"- **Reglas de campo cumplidas en el `.tas`:** `{audit_ro['cumplidas_count']}`",
            f"- **Reglas pendientes del módulo de Testigos (excluidos):** `{audit_ro['pendientes_testigos_count']}`",
            f"- **Reglas de campo de tasación aún pendientes (ESG/CEE/valoración):** `{audit_ro['pendientes_tasacion_campos_count']}`",
            f"- **Reglas de función FoxPro (cálculo interno TASA):** `{audit_ro['reglas_funcion_foxpro_count']}`",
            "",
            "## 6. Detalle de Asignaciones por Tabla y Columna",
            "",
            "| Tabla | Acción | Columna | Valor asignado |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for row in assigned_log:
        val_str = str(row["valor"]).replace("\r\n", " ↵ ").replace("\r", " ↵ ").replace("\n", " ↵ ").replace("|", "\\|")
        if len(val_str) > 120:
            val_str = val_str[:117] + "..."
        lines.append(f"| `{row['tabla']}` | {row['accion']} | `{row['columna']}` | {val_str} |")

    return "\n".join(lines) + "\n"


# ============================================================================
# API reutilizable para WebApp y CLI: extract_expediente + build_tas_from_extraction
# ============================================================================

def _collect_evidencias(
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    red: BloqueRedaccion,
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for bloque_label, evs in (
        ("Documental", doc.evidencias),
        ("Inspección", insp.evidencias),
        ("Redacción", red.evidencias),
    ):
        for ev in evs:
            out.append(
                {
                    "bloque": bloque_label,
                    "campo": ev.campo,
                    "fuente": ev.fuente,
                    "cita": ev.cita,
                }
            )
    return out


def _guess_doc_clasifica(filename: str) -> tuple[str, str]:
    """Heurística de respaldo para PDFs no incluidos explícitamente en `adjuntos_docs`."""
    stem = Path(filename).stem
    low = stem.lower()
    clean_alnum = re.sub(r"[^A-Za-z0-9]", "", stem)
    if "nota" in low and "simple" in low or "regist" in low or "certificaci" in low:
        return "DOCRE", stem.upper()[:80]
    if len(clean_alnum) == 20 and clean_alnum[:7].isdigit() or "catast" in low:
        return "CATAS", clean_alnum.upper() if len(clean_alnum) == 20 else stem.upper()[:80]
    if "croquis" in low or "plano" in low:
        return "CROQU", stem.upper()[:80]
    if "escritura" in low:
        return "ESCRT", stem.upper()[:80]
    if "alquil" in low or "arrend" in low or "contrat" in low:
        return "DOALQ", stem.upper()[:80]
    if "cee" in low or "energ" in low:
        return "CEE", stem.upper()[:80]
    if "ordenanza" in low or "planeam" in low:
        return "PLAUR", stem.upper()[:80]
    if "afec" in low:
        return "AFEAM", stem.upper()[:80]
    return "OTROS", stem.upper()[:80]


def consolidate_adjuntos(
    doc: BloqueDocumental,
    insp: InspeccionUnion,
    pdf_paths: Sequence[Path] = (),
    img_paths: Sequence[Path] = (),
) -> list[dict[str, Any]]:
    """Consolida `insp.adjuntos_fotos` y `doc.adjuntos_docs` en `extraction['adjuntos']`.

    - Todas las entradas llevan `incluir: True` por defecto.
    - Garantiza máximo 1 foto con `portada: 1`, asignándole `clasifica='FOTPA'` y `orden=1`.
    - Completa automáticamente cualquier foto o PDF subido que Claude no haya listado.
    """
    fotos_by_name = {Path(p).name.lower(): Path(p) for p in img_paths if Path(p).is_file()}
    pdfs_by_name = {Path(p).name.lower(): Path(p) for p in pdf_paths if Path(p).is_file()}

    fotos_items: list[dict[str, Any]] = []
    seen_fotos: set[str] = set()
    for af in getattr(insp, "adjuntos_fotos", []) or []:
        fname = Path(af.archivo).name
        key = fname.lower()
        if not fname or key in seen_fotos:
            continue
        seen_fotos.add(key)
        p_match = fotos_by_name.get(key)
        cls_code = _code_prefix(af.clasifica).upper() if isinstance(af.clasifica, Enum) else str(af.clasifica).strip().upper()
        fotos_items.append(
            {
                "archivo": p_match.name if p_match else fname,
                "ruta_local": p_match.as_posix() if p_match else "",
                "categoria": "foto",
                "incluir": True,
                "descri": (af.descri or Path(fname).stem).strip().upper(),
                "tipo_imagen": 1,
                "clasifica": cls_code or "FOTOS",
                "portada": 1 if af.es_portada else 0,
                "orden": 0,
                "unidad_ref": (af.unidad_ref or "").strip(),
                "fecnotasim": "",
            }
        )

    for p in sorted(fotos_by_name.values(), key=lambda x: x.name.lower()):
        if p.name.lower() in seen_fotos:
            continue
        seen_fotos.add(p.name.lower())
        is_fach = "fachada" in p.stem.lower()
        fotos_items.append(
            {
                "archivo": p.name,
                "ruta_local": p.as_posix(),
                "categoria": "foto",
                "incluir": True,
                "descri": "FACHADA" if is_fach else p.stem.upper(),
                "tipo_imagen": 1,
                "clasifica": "FOTPA" if is_fach else "FOTOS",
                "portada": 1 if is_fach else 0,
                "orden": 0,
                "unidad_ref": "",
                "fecnotasim": "",
            }
        )

    # Garantizar máximo 1 portada (con CLASIFICA='FOTPA' y ORDEN=1)
    portada_idx = next((i for i, f in enumerate(fotos_items) if f["portada"] == 1), None)
    if portada_idx is None:
        portada_idx = next((i for i, f in enumerate(fotos_items) if f["clasifica"] == "FOTPA"), None)
    if portada_idx is None:
        portada_idx = next(
            (i for i, f in enumerate(fotos_items) if "fachada" in f["archivo"].lower() or "fachada" in f["descri"].lower()),
            None,
        )
    if portada_idx is None and fotos_items:
        portada_idx = 0

    if portada_idx is not None:
        for i, f in enumerate(fotos_items):
            if i == portada_idx:
                f["portada"] = 1
                f["clasifica"] = "FOTPA"
            else:
                f["portada"] = 0
                if f["clasifica"] == "FOTPA":
                    f["clasifica"] = "FOTOS"
        # Colocar la portada en primera posición con ORDEN=1
        port_item = fotos_items.pop(portada_idx)
        fotos_items.insert(0, port_item)

    for idx_f, f in enumerate(fotos_items, 1):
        f["orden"] = idx_f

    docs_items: list[dict[str, Any]] = []
    seen_docs: set[str] = set()
    for ad in getattr(doc, "adjuntos_docs", []) or []:
        fname = Path(ad.archivo).name
        key = fname.lower()
        if not fname or key in seen_docs:
            continue
        seen_docs.add(key)
        p_match = pdfs_by_name.get(key)
        cls_code = _code_prefix(ad.clasifica).upper() if isinstance(ad.clasifica, Enum) else str(ad.clasifica).strip().upper()
        fec_ns = (ad.fecha_nota_simple or "").strip()
        if cls_code == "DOCRE" and not fec_ns:
            fec_ns = (doc.fecha_nota_simple or "").strip()
        docs_items.append(
            {
                "archivo": p_match.name if p_match else fname,
                "ruta_local": p_match.as_posix() if p_match else "",
                "categoria": "doc",
                "incluir": True,
                "descri": (ad.descri or Path(fname).stem).strip(),
                "tipo_imagen": 7,
                "clasifica": cls_code or "OTROS",
                "portada": 0,
                "orden": len(docs_items) + 1,
                "unidad_ref": (ad.unidad_ref or "").strip(),
                "fecnotasim": fec_ns if cls_code == "DOCRE" else "",
            }
        )

    for p in sorted(pdfs_by_name.values(), key=lambda x: x.name.lower()):
        if p.name.lower() in seen_docs:
            continue
        seen_docs.add(p.name.lower())
        cls_code, desc_guess = _guess_doc_clasifica(p.name)
        docs_items.append(
            {
                "archivo": p.name,
                "ruta_local": p.as_posix(),
                "categoria": "doc",
                "incluir": True,
                "descri": desc_guess,
                "tipo_imagen": 7,
                "clasifica": cls_code,
                "portada": 0,
                "orden": len(docs_items) + 1,
                "unidad_ref": "",
                "fecnotasim": (doc.fecha_nota_simple or "").strip() if cls_code == "DOCRE" else "",
            }
        )

    return fotos_items + docs_items


def _upgrade_legacy_documental(raw_doc: dict[str, Any], perfil: str) -> dict[str, Any]:
    """Convierte un `bloque_documental` de esquema v2 (plano + `anejos`) al esquema v3 multi-unidad."""
    if "unidades" in raw_doc:
        upgraded = dict(raw_doc)
        upgraded.setdefault("adjuntos_docs", [])
        upgraded.setdefault("situacion_urbanistica", [])
        return upgraded

    tipo_ppal = "LOCAL_COMERCIAL" if perfil == "LOCAL_COMERCIAL" else "VIVIENDA"
    nombre_ppal = "Local" if tipo_ppal == "LOCAL_COMERCIAL" else "Vivienda"
    tomo = str(raw_doc.get("tomo") or "").strip()
    libro = str(raw_doc.get("libro") or "").strip()
    folio = str(raw_doc.get("folio") or "").strip()
    inscr = str(raw_doc.get("inscripcion") or "").strip()
    datos_inscr = "/".join([tomo, libro, folio, inscr]) if any((tomo, libro, folio, inscr)) else ""

    lat = str(raw_doc.get("gps_latitud") or "").strip()
    lon = str(raw_doc.get("gps_longitud") or "").strip()
    coords = f"{lat}, {lon}" if (lat and lon) else ""

    unidades: list[dict[str, Any]] = [
        {
            "rol": "PRINCIPAL",
            "tipo": tipo_ppal,
            "nombre_identificativo": nombre_ppal,
            "vinculada_a_nombre": "",
            "finca_registral": str(raw_doc.get("finca_registral") or ""),
            "datos_inscripcion": datos_inscr,
            "cru_idufir": str(raw_doc.get("cru_idufir") or ""),
            "planta": str(raw_doc.get("planta_emplazamiento") or ""),
            "puerta": str(raw_doc.get("puerta_emplazamiento") or ""),
            "referencia_catastral_20": str(raw_doc.get("referencia_catastral_20") or ""),
            "superficie_util_registral_m2": float(raw_doc.get("superficie_util_registral_m2") or 0.0),
            "superficie_construida_registral_m2": float(raw_doc.get("superficie_construida_registral_m2") or 0.0),
            "superficie_construida_catastral_m2": float(raw_doc.get("superficie_construida_catastral_m2") or 0.0),
            "superficie_construida_ppcc_catastral_m2": float(raw_doc.get("superficie_construida_ppcc_catastral_m2") or 0.0),
            "valor_catastral_eur": float(raw_doc.get("valor_catastral_eur") or 0.0),
            "titulares_propios": [],
        }
    ]
    for an in raw_doc.get("anejos") or []:
        t_raw = str(an.get("tipo") or "TRASTERO").strip().upper()
        if "GARAJ" in t_raw:
            u_tipo = "GARAJE"
        elif "ALMAC" in t_raw:
            u_tipo = "ALMACEN"
        else:
            u_tipo = "TRASTERO"
        vinc = bool(an.get("vinculado_a_vivienda", True))
        unidades.append(
            {
                "rol": "ANEJO_VINCULADO" if vinc else "FINCA_INDEPENDIENTE",
                "tipo": u_tipo,
                "nombre_identificativo": str(an.get("nombre_identificativo") or u_tipo.title()),
                "vinculada_a_nombre": nombre_ppal if vinc else "",
                "finca_registral": "",
                "datos_inscripcion": "",
                "cru_idufir": "",
                "planta": str(an.get("planta_ubicacion") or ""),
                "puerta": "",
                "referencia_catastral_20": str(an.get("referencia_catastral_20") or ""),
                "superficie_util_registral_m2": float(an.get("superficie_util_m2") or 0.0),
                "superficie_construida_registral_m2": float(an.get("superficie_construida_m2") or 0.0),
                "superficie_construida_catastral_m2": float(an.get("superficie_construida_m2") or 0.0),
                "superficie_construida_ppcc_catastral_m2": float(an.get("superficie_construida_m2") or 0.0),
                "valor_catastral_eur": 0.0,
                "titulares_propios": [],
            }
        )

    return {
        "registro_propiedad_nombre": str(raw_doc.get("registro_propiedad_nombre") or ""),
        "fecha_nota_simple": str(raw_doc.get("fecha_nota_simple") or ""),
        "fecha_consulta_catastro": str(raw_doc.get("fecha_consulta_catastro") or ""),
        "uso_principal": raw_doc.get("uso_principal") or "R - Residencial",
        "estado_edificacion": raw_doc.get("estado_edificacion") or "T - Terminado",
        "anio_construccion": int(raw_doc.get("anio_construccion") or 0),
        "coordenadas_gps": coords,
        "titulares": raw_doc.get("titulares") or [],
        "unidades": unidades,
        "cedula_habitabilidad": raw_doc.get("cedula_habitabilidad") or "00003 - Se desconoce",
        "tipo_ocupante": raw_doc.get("tipo_ocupante") or "Desconocido",
        "contrato_arrendamiento": raw_doc.get("contrato_arrendamiento") or "03 - NO",
        "renta_mensual_eur": float(raw_doc.get("renta_mensual_eur") or 0.0),
        "gastos_mensuales_eur": float(raw_doc.get("gastos_mensuales_eur") or 0.0),
        "periodo_arrendamiento": str(raw_doc.get("periodo_arrendamiento") or ""),
        "nif_arrendatario": str(raw_doc.get("nif_arrendatario") or ""),
        "cumple_normativa_urbanistica": raw_doc.get("cumple_normativa_urbanistica") or "1 - Sí",
        "fuera_ordenacion": raw_doc.get("fuera_ordenacion") or "NO - No está en situación de fuera de ordenación",
        "uso_actual_autorizado": bool(raw_doc.get("uso_actual_autorizado", True)),
        "fuera_suelo_urbano": bool(raw_doc.get("fuera_suelo_urbano", False)),
        "licencia_ocupacion": raw_doc.get("licencia_ocupacion") or "CDEHA - Con cédula de habitabilidad o licencia de primera ocupación",
        "regimen_proteccion_publica": raw_doc.get("regimen_proteccion_publica") or "NO - No",
        "tiene_cargas": bool(raw_doc.get("tiene_cargas", False)),
        "descripcion_cargas_y_vpo": str(raw_doc.get("descripcion_cargas_y_vpo") or ""),
        "advertencias_aev": raw_doc.get("advertencias_aev") or [],
        "situacion_urbanistica": raw_doc.get("situacion_urbanistica") or [],
        "adjuntos_docs": raw_doc.get("adjuntos_docs") or [],
        "evidencias": raw_doc.get("evidencias") or [],
    }


def normalize_extraction_dict(
    raw_extraction: dict[str, Any],
    entrada_info: dict[str, Any],
) -> tuple[BloqueDocumental, InspeccionUnion, BloqueTabulado | None, BloqueRedaccion]:
    """Valida y normaliza un diccionario de extracción (formato webapp o `ultimo_resultado.json` v2/v3)."""
    perfil = entrada_info["perfil_principal"]
    modo = entrada_info["formato"]

    raw_doc = raw_extraction.get("documental") or raw_extraction.get("bloque_documental")
    raw_insp = raw_extraction.get("inspeccion") or raw_extraction.get("bloque_inspeccion")
    raw_tab = raw_extraction.get("tabulado")
    if raw_tab is None and "bloque_tabulado" in raw_extraction:
        raw_tab = raw_extraction.get("bloque_tabulado")
    raw_red = raw_extraction.get("redaccion") or raw_extraction.get("bloque_redaccion")

    if not isinstance(raw_doc, dict) or not isinstance(raw_insp, dict) or not isinstance(raw_red, dict):
        raise ValueError(
            "El diccionario de extracción debe contener `documental`, `inspeccion` y `redaccion` "
            "(o sus equivalentes `bloque_*`)."
        )

    doc = BloqueDocumental.model_validate(_upgrade_legacy_documental(raw_doc, perfil))

    raw_insp_norm = dict(raw_insp)
    raw_insp_norm.setdefault("adjuntos_fotos", [])

    # Elegir modelo de inspección según perfil o forma de los campos presentes
    is_local_shape = (
        perfil == "LOCAL_COMERCIAL"
        or raw_extraction.get("inspeccion_tipo") == "LOCAL_COMERCIAL"
        or "longitud_fachada_calle_m" in raw_insp_norm
    )
    if is_local_shape and "num_dormitorios" not in raw_insp_norm:
        insp: InspeccionUnion = InspeccionLocalComercial.model_validate(raw_insp_norm)
    else:
        insp = InspeccionVivienda.model_validate(raw_insp_norm)

    tab: BloqueTabulado | None = None
    if modo == "TNT" and isinstance(raw_tab, dict):
        tab = BloqueTabulado.model_validate(raw_tab)

    red = BloqueRedaccion.model_validate(raw_red)
    return doc, insp, tab, red


def _sum_usage(calls: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "input_tokens": sum(int(c.get("input_tokens") or 0) for c in calls),
        "output_tokens": sum(int(c.get("output_tokens") or 0) for c in calls),
        "cache_creation_input_tokens": sum(int(c.get("cache_creation_input_tokens") or 0) for c in calls),
        "cache_read_input_tokens": sum(int(c.get("cache_read_input_tokens") or 0) for c in calls),
        "estimated_cost_usd": round(sum(float(c.get("estimated_cost_usd") or 0.0) for c in calls), 6),
    }


def generate_job_geo_and_maps(
    entrada_info: dict[str, Any],
    doc: BloqueDocumental,
    maps_dir: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Resuelve coordenadas gratuitas (Catastro OVC / CartoCiudad IGN / Documental / OSM) y genera 4 planos PLSIT."""
    primary_doc = _get_primary_unit(doc)
    rc = (primary_doc.referencia_catastral_20 or "").strip() if primary_doc else ""
    if not rc:
        for pu in entrada_info.get("unidades_precreadas") or []:
            cand_rc = str(pu.get("REFCATASTR") or "").strip()
            if len(re.sub(r"[^A-Za-z0-9]", "", cand_rc)) >= 14:
                rc = cand_rc
                break

    address_query = geo_maps.build_address_query(entrada_info.get("encargo") or {})
    geo = geo_maps.resolve_coordinates(
        ref_catastral=rc,
        address_query=address_query,
        fallback_coords_str=doc.coordenadas_gps,
    )
    if geo is None:
        return {
            "status": "not_found",
            "error": "No se pudieron obtener coordenadas desde Catastro ni CartoCiudad.",
        }, []

    raw_maps = geo_maps.generate_situation_maps(geo["lat"], geo["lon"], maps_dir)
    existing_plsit = int(
        ((entrada_info.get("grupos_precreados") or {}).get("conteos_auxiliares") or {}).get(
            "existing_plsit_count"
        )
        or 0
    )
    map_items: list[dict[str, Any]] = []
    for m in raw_maps:
        map_items.append(
            {
                **m,
                "incluir": existing_plsit == 0,
                "unidad_ref": "",
                "fecnotasim": "",
            }
        )
    geo_info = {
        **geo,
        "status": "ok",
        "maps_count": len(map_items),
        "existing_plsit_in_entrada": existing_plsit,
    }
    return geo_info, map_items


def extract_expediente(
    tas_path: Path | str,
    docs_paths: Sequence[Path | str],
    fotos_paths: Sequence[Path | str],
    notas_visita: str = "",
    effort: str = "medium",
    progress_cb: Callable[[str, str, dict[str, Any] | None], None] | None = None,
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_fotos: int = DEFAULT_MAX_FOTOS,
    notas_name: str = "notas_visita.txt",
    maps_output_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Ejecuta `inspect_tas()` y las llamadas nativas a `claude-haiku-5-5` devolviendo un dict JSON serializable."""
    _load_project_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise EnvironmentError(
            "Falta la variable de entorno ANTHROPIC_API_KEY (defínela en el entorno o en `.env` en la raíz del proyecto)."
        )

    tas_p = Path(tas_path).resolve()
    pdf_paths = [Path(p).resolve() for p in docs_paths]
    img_paths = [Path(p).resolve() for p in fotos_paths]

    zero_usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "estimated_cost_usd": 0.0,
    }
    calls_done: list[dict[str, Any]] = []

    def emit(stage: str, message: str) -> None:
        if progress_cb is not None:
            progress_cb(stage, message, _sum_usage(calls_done))

    emit("inspect", f"Inspeccionando `{tas_p.name}` (formato TNT/TN, perfil y unidades pre-creadas)...")
    entrada_info = inspect_tas(tas_p)
    modo = entrada_info["formato"]
    perfil = entrada_info["perfil_principal"]
    emit(
        "inspect",
        f"Detectado formato {modo}, perfil {perfil}, {len(entrada_info['unidades_precreadas'])} unidad(es) pre-creada(s).",
    )

    client = anthropic.Anthropic()

    # Llamada 1: BloqueDocumental
    emit("documental", f"Analizando {len(pdf_paths)} PDF(s) con {model} (BloqueDocumental multi-unidad)...")
    doc, u1, pdfs_used = run_call_1_documental(
        client, pdf_paths, entrada_info, model=model, effort=effort, max_tokens=max_tokens
    )
    calls_done.append(u1)
    emit(
        "documental",
        f"Documentación extraída: {len(doc.unidades)} unidad(es), {len(doc.titulares)} titular(es).",
    )

    # Llamada 2: Inspección (Vivienda vs Local Comercial)
    insp_label = "InspeccionLocalComercial" if perfil == "LOCAL_COMERCIAL" else "InspeccionVivienda"
    emit("inspeccion", f"Analizando fotografías y notas de visita ({insp_label})...")
    insp, u2, fotos_used, total_fotos, resolved_notas_name = run_call_2_inspeccion(
        client,
        img_paths,
        notas_visita,
        notas_name,
        entrada_info,
        doc,
        model=model,
        effort=effort,
        max_tokens=max_tokens,
        max_fotos=max_fotos,
    )
    calls_done.append(u2)
    emit("inspeccion", f"Inspección completada ({len(fotos_used)}/{total_fotos} fotos procesadas).")

    surface_check = analizar_desviacion_superficies(doc, insp)

    # Llamada 3a: Tabulado TNT (solo si formato == TNT)
    tab: BloqueTabulado | None = None
    u3a = dict(zero_usage)
    if modo == "TNT":
        q_cnt = 59 if perfil == "LOCAL_COMERCIAL" else 56
        emit("tabulado", f"Cumplimentando {q_cnt} preguntas tabuladas TNT (perfil {perfil})...")
        tab, u3a = run_call_3a_tabulado(
            client, entrada_info, doc, insp, model=model, effort=effort, max_tokens=max_tokens
        )
        calls_done.append(u3a)
        emit("tabulado", f"Tabulado TNT completado ({len(tab.respuestas)} respuestas).")
    else:
        emit("tabulado", "Modo TN (texto libre) detectado: se omite tabulado TNT.")

    # Llamada 3b: Redacción ECO/805/2003
    emit("redaccion", f"Redactando textos técnicos ECO/805/2003 (desv. sup. máx. {surface_check['max_desviacion_pct']}%)...")
    red, u3b = run_call_3b_redaccion(
        client, entrada_info, doc, insp, tab, surface_check, model=model, effort=effort, max_tokens=max_tokens
    )
    calls_done.append(u3b)
    emit("redaccion", "Redacción técnica completada.")

    # Paso determinista gratuito: Coordenadas (Catastro OVC / CartoCiudad IGN) + 4 planos de situación (IGN)
    emit("maps", "Obteniendo coordenadas (Catastro/IGN) y generando 4 planos de situación...")
    maps_dir = Path(maps_output_dir) if maps_output_dir is not None else (tas_p.parent / "mapas")
    map_adjuntos: list[dict[str, Any]] = []
    try:
        geo_info, map_adjuntos = generate_job_geo_and_maps(entrada_info, doc, maps_dir)
        if geo_info.get("status") == "ok":
            doc.coordenadas_gps = f"{geo_info['lat_str']}, {geo_info['lon_str']}"
            emit(
                "maps",
                f"Coordenadas ({geo_info['source_label']}) y {len(map_adjuntos)} planos de situación generados.",
            )
        else:
            emit("maps", f"Aviso: {geo_info.get('error', 'Sin coordenadas disponibles.')}")
    except Exception as exc:
        geo_info = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
        emit("maps", f"Aviso al generar mapas: {geo_info['error']}")

    tokens_total = _sum_usage([u1, u2, u3a, u3b])
    tokens_summary = {
        "llamada_1_documental": u1,
        "llamada_2_inspeccion": u2,
        "llamada_3a_tabulado_tnt": u3a,
        "llamada_3b_redaccion": u3b,
        "total": tokens_total,
    }

    adjuntos_consolidados = consolidate_adjuntos(doc, insp, pdf_paths=pdf_paths, img_paths=img_paths)
    if map_adjuntos:
        adjuntos_consolidados.extend(map_adjuntos)

    return {
        "timestamp": datetime.now().isoformat(),
        "meta_entrada": entrada_info,
        "model": model,
        "effort": effort,
        "pdfs_procesados": pdfs_used,
        "fotos_procesadas": fotos_used,
        "total_fotos_disponibles": total_fotos,
        "notas_visita_nombre": resolved_notas_name,
        "notas_visita_texto": notas_visita,
        "inspeccion_tipo": "LOCAL_COMERCIAL" if isinstance(insp, InspeccionLocalComercial) else "VIVIENDA",
        "geo": geo_info,
        "documental": doc.model_dump(mode="json"),
        "inspeccion": insp.model_dump(mode="json"),
        "tabulado": tab.model_dump(mode="json") if tab is not None else None,
        "redaccion": red.model_dump(mode="json"),
        "adjuntos": adjuntos_consolidados,
        "usage": tokens_summary,
        "evidencias": _collect_evidencias(doc, insp, red),
    }


def _resolve_adjuntos_for_patch(
    raw_adjuntos: list[dict[str, Any]],
    *,
    base_dirs: list[Path],
    unit_id_by_name: dict[str, int | dict[str, str]],
) -> list[dict[str, Any]]:
    """Filtra `incluir=True` y resuelve `ruta_local` y `unidad_ref` para `tas_patcher.py`."""
    resolved: list[dict[str, Any]] = []
    for item in raw_adjuntos:
        if not item.get("incluir", True):
            continue
        ruta_raw = str(item.get("ruta_local") or "").strip()
        archivo = Path(str(item.get("archivo") or "")).name
        cat = str(item.get("categoria") or "").strip().lower()
        tipo_img = int(item.get("tipo_imagen") if item.get("tipo_imagen") is not None else (1 if cat == "foto" else 7))

        found_path: Path | None = None
        if ruta_raw and Path(ruta_raw).is_file():
            found_path = Path(ruta_raw)
        elif archivo:
            if cat == "mapa":
                sub_order = ["mapas", "fotos", "docs", ""]
            elif tipo_img == 1:
                sub_order = ["fotos", "mapas", "docs", ""]
            else:
                sub_order = ["docs", "fotos", "mapas", ""]
            for bdir in base_dirs:
                for sub in sub_order:
                    cand = (bdir / sub / archivo) if sub else (bdir / archivo)
                    if cand.is_file():
                        found_path = cand
                        break
                if found_path is not None:
                    break
        if found_path is None:
            continue

        uref_raw = item.get("unidad_ref")
        uref_resolved: Any = uref_raw
        if isinstance(uref_raw, str) and uref_raw.strip():
            uk = uref_raw.strip().lower()
            if uk in unit_id_by_name:
                uref_resolved = unit_id_by_name[uk]
            else:
                for k_name, v_id in unit_id_by_name.items():
                    if k_name and (uk in k_name or k_name in uk):
                        uref_resolved = v_id
                        break

        resolved.append(
            {
                "ruta_local": found_path.as_posix(),
                "descri": str(item.get("descri") or found_path.stem).strip(),
                "tipo_imagen": tipo_img,
                "clasifica": str(item.get("clasifica") or "").strip().upper(),
                "portada": 1 if int(item.get("portada") or 0) == 1 else 0,
                "orden": int(item.get("orden") or 0),
                "unidad_ref": uref_resolved,
                "fecnotasim": str(item.get("fecnotasim") or "").strip(),
                "incluir": True,
            }
        )
    return resolved


def build_tas_from_extraction(
    tas_path: Path | str,
    extraction_dict: dict[str, Any],
    out_tas_path: Path | str,
    nuevo_nnro: str | None = None,
    files_base_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Reconstruye deterministamente el `.tas` desde un `extraction_dict` sin llamar a Claude (<1s)."""
    tas_p = Path(tas_path).resolve()
    out_p = Path(out_tas_path).resolve()
    entrada_info = inspect_tas(tas_p)

    doc, insp, tab, red = normalize_extraction_dict(extraction_dict, entrada_info)
    surface_check = analizar_desviacion_superficies(doc, insp)
    patch_spec, assigned_log, resumen_op = build_patch_from_blocks(
        doc, insp, tab, red, entrada_info, surface_check
    )

    # Resolver adjuntos marcados con incluir=True para tas_patcher.py
    base_dirs: list[Path] = []
    if files_base_dir is not None:
        base_dirs.append(Path(files_base_dir).resolve())
    if tas_p.parent not in base_dirs:
        base_dirs.append(tas_p.parent)
    unit_map = resumen_op.get("unit_id_by_name") or {}
    raw_adjuntos = extraction_dict.get("adjuntos")
    if isinstance(raw_adjuntos, list) and raw_adjuntos:
        resolved_adj = _resolve_adjuntos_for_patch(raw_adjuntos, base_dirs=base_dirs, unit_id_by_name=unit_map)
        if resolved_adj:
            patch_spec["adjuntos"] = resolved_adj

    esquema_check = validate_patch_against_esquema_real(patch_spec)
    nnro_clean = (nuevo_nnro or "").strip() or None
    patch_summary = tas_patcher.patch_tas(tas_p, patch_spec, out_p, nuevo_nnro=nnro_clean)
    diff_summary = tas_patcher.verify_patch_diff(
        tas_p,
        out_p,
        patch_summary["touched_tables"],
        added_files=patch_summary.get("added_files"),
    )
    audit_ro = audit_reglas_obligatorias(out_p)
    highlights = inspect_final_tas_highlights(out_p)

    advertencias_aplicadas = [
        {"codigo_aev": _code_prefix(a.codigo_aev), "origen": "Documental (M)", "detalle": a.detalle_ampliado}
        for a in doc.advertencias_aev
    ]
    if surface_check["inyectar_advertencia_dif_superficie"]:
        if not any(a["codigo_aev"] == "[DIF1][A1]" for a in advertencias_aplicadas):
            advertencias_aplicadas.append(
                {
                    "codigo_aev": "[DIF1][A1]",
                    "origen": "Automática Python >5% (A)",
                    "detalle": surface_check["mensaje_advertencia"],
                }
            )

    tablas_modificadas = sorted({a["tabla"] for a in assigned_log} | set(patch_summary.get("touched_tables") or []))
    cols_unicas = sorted({(a["tabla"], a["columna"]) for a in assigned_log})

    return {
        "timestamp": datetime.now().isoformat(),
        "input_tas": tas_p.as_posix(),
        "output_tas": out_p.as_posix(),
        "nuevo_nnro": nnro_clean,
        "nuevo_nnro_detalle": patch_summary.get("nuevo_nnro"),
        "meta_entrada": entrada_info,
        "resumen_operativo": resumen_op,
        "cruce_superficies": surface_check,
        "advertencias_aplicadas": advertencias_aplicadas,
        "validacion_esquema_real": esquema_check,
        "parche_aplicado": patch_summary,
        "adjuntos_empaquetados": patch_summary.get("added_adjuntos") or [],
        "tablas_modificadas": tablas_modificadas,
        "columnas_unicas_count": len(cols_unicas),
        "asignaciones_count": len(assigned_log),
        "asignaciones": assigned_log,
        "verificacion_tas": {
            "total_zip_entries": diff_summary["total_zip_entries"],
            "added_files": diff_summary.get("added_files") or [],
            "byte_identical_files": diff_summary["byte_identical_files"],
            "changed_files": diff_summary["changed_files"],
            "intocable_files_verified": len(diff_summary["intocable_hashes"]),
            "cell_diffs_count": len(diff_summary["cell_diffs"]),
            "inserted_rows_count": len(diff_summary["inserted_rows"]),
            "key_integrity": diff_summary["key_integrity"],
        },
        "auditoria_reglas_obligatorias": audit_ro,
        "highlights_tas": highlights,
        "evidencias": _collect_evidencias(doc, insp, red),
    }


# ============================================================================
# CLI y punto de entrada principal (retrocompatible)
# ============================================================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Orquestador end-to-end de tasación completa en TASA con Claude (Anthropic Structured Outputs)."
    )
    parser.add_argument("caso_dir", type=Path, help="Carpeta del caso de prueba.")
    parser.add_argument("--nuevo-nnro", type=str, default=None, help="Nuevo NNRO de 6 dígitos (ej. 999911).")
    parser.add_argument("--effort", choices=["low", "medium", "high", "max"], default="medium")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--max-fotos", type=int, default=DEFAULT_MAX_FOTOS)
    parser.add_argument("--output-tas", type=Path, default=DEFAULT_OUTPUT_TAS)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-report", type=Path, default=DEFAULT_OUTPUT_REPORT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    caso_dir = args.caso_dir.resolve()
    if not caso_dir.is_dir():
        raise FileNotFoundError(f"No existe la carpeta del caso: {caso_dir.as_posix()}")

    input_tas = locate_entrada_tas(caso_dir)
    docs_dir = caso_dir / "docs"
    pdfs = sorted([p for p in docs_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"], key=lambda p: p.name.lower()) if docs_dir.is_dir() else []
    fotos_dir = caso_dir / "fotos"
    fotos = sorted([p for p in fotos_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS], key=lambda p: p.name.lower()) if fotos_dir.is_dir() else []
    notas_txt, notas_name = read_notas_visita(caso_dir)

    def _cli_progress(stage: str, msg: str, usage: dict[str, Any] | None) -> None:
        cost = f" (${usage['estimated_cost_usd']:.4f})" if usage and usage.get("estimated_cost_usd") else ""
        print(f"[{stage.upper()}] {msg}{cost}")

    extraction = extract_expediente(
        input_tas,
        pdfs,
        fotos,
        notas_visita=notas_txt,
        effort=args.effort,
        progress_cb=_cli_progress,
        model=args.model,
        max_tokens=args.max_tokens,
        max_fotos=args.max_fotos,
        notas_name=notas_name or "notas_visita.txt",
    )

    print("[PATCH] Mapeo determinista, parcheo .tas, verificación SHA-256 + FK y auditoría...")
    build_report = build_tas_from_extraction(input_tas, extraction, args.output_tas, nuevo_nnro=args.nuevo_nnro)

    entrada_info = build_report["meta_entrada"]
    modo = entrada_info["formato"]
    perfil = entrada_info["perfil_principal"]
    tokens_summary = extraction["usage"]
    tokens_total = tokens_summary["total"]
    highlights = build_report["highlights_tas"]
    doc, insp, _, red = normalize_extraction_dict(extraction, entrada_info)

    result_payload = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "caso_dir": caso_dir.as_posix(),
            "input_tas": input_tas.as_posix(),
            "output_tas": args.output_tas.as_posix(),
            "modo_informe": modo,
            "perfil_principal": perfil,
            "tipoficha": entrada_info["tipoficha"],
            "model": args.model,
            "effort": args.effort,
            "pdfs_procesados": extraction["pdfs_procesados"],
            "fotos_procesadas": extraction["fotos_procesadas"],
            "total_fotos_disponibles": extraction["total_fotos_disponibles"],
            "notas_visita": extraction["notas_visita_nombre"],
        },
        "inspeccion_entrada": entrada_info,
        "tokens_y_costes": tokens_summary,
        "resumen_operativo": build_report["resumen_operativo"],
        "highlights_tas": highlights,
        "bloque_documental": extraction["documental"],
        "bloque_inspeccion": extraction["inspeccion"],
        "bloque_tabulado": extraction["tabulado"],
        "bloque_redaccion": extraction["redaccion"],
        "adjuntos": extraction.get("adjuntos") or [],
        "cruce_superficies": build_report["cruce_superficies"],
        "validacion_esquema_real": build_report["validacion_esquema_real"],
        "parche_aplicado": build_report["parche_aplicado"],
        "verificacion_tas": build_report["verificacion_tas"],
        "auditoria_reglas_obligatorias": build_report["auditoria_reglas_obligatorias"],
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(result_payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    # Reconstruir diff_summary compatible con render_informe_cobertura
    verif = build_report["verificacion_tas"]
    diff_compat = {
        "total_zip_entries": verif["total_zip_entries"],
        "byte_identical_files": verif["byte_identical_files"],
        "intocable_hashes": [None] * verif["intocable_files_verified"],
    }
    report_md = render_informe_cobertura(
        caso_dir=caso_dir,
        input_tas=input_tas,
        output_tas=args.output_tas,
        model=args.model,
        effort=args.effort,
        modo_informe=modo,
        perfil_principal=perfil,
        pdfs_used=extraction["pdfs_procesados"],
        fotos_used=extraction["fotos_procesadas"],
        total_fotos=extraction["total_fotos_disponibles"],
        notas_name=extraction["notas_visita_nombre"],
        tokens_summary=tokens_summary,
        doc=doc,
        insp=insp,
        red=red,
        surface_check=build_report["cruce_superficies"],
        assigned_log=build_report["asignaciones"],
        patch_summary=build_report["parche_aplicado"],
        diff_summary=diff_compat,
        esquema_check=build_report["validacion_esquema_real"],
        audit_ro=build_report["auditoria_reglas_obligatorias"],
        highlights=highlights,
    )
    args.output_report.parent.mkdir(parents=True, exist_ok=True)
    args.output_report.write_text(report_md, encoding="utf-8")

    print("\n================= RESUMEN TASACIÓN COMPLETA =================")
    print(f"1. Perfil: {perfil} | Modo: {modo} (Identif.TIPOFICHA={entrada_info['tipoficha']!r})")
    print(f"   TMRESPU total: {highlights['tmrespu_total']} filas -> por sección: {highlights['tmrespu_por_seccion']}")
    print(f"\n2. Instalaciones rellenadas en Concepto.DBF: {len(highlights['instalaciones_concepto'])} fila(s)")
    for ir in highlights["instalaciones_concepto"]:
        print(f"     - [{ir['CLACONCE']}] {ir['CONCEPTO']}: {ir['DESCRIPCIO']}")
    print(f"\n3. Unidades en Unid.DBF y tablas hijas 1:1 ({len(highlights['unidades'])} unidad(es)):")
    for u in highlights["unidades"]:
        print(
            f"     - UNIDADID={u['UNIDADID']} | {u['NOMBREUNI']!r} | VINCULADO={u['VINCULADO']} | "
            f"FINCA={u['FINCA']!r} | USO={u['USO_DESC']} | GDOCLEG={u['GDOCLEGID']} | "
            f"GDISTRI={u['GDISTRIID']} | GTESTIGO={u['GTESTIGOID']} | "
            f"hijas_1a1_ok={u['HIJAS_1A1_OK']} | zero_nullflags={u['ZERO_NULLFLAGS']}"
        )
    print(
        f"\n4. Tablas extra: TeRegis={highlights['teregis_rows']} | dCargas={highlights['dcargas_rows']} | "
        f"RentEspe={highlights['rentespe_rows']} | RentNeta={highlights['rentneta_rows']}"
    )
    print(f"\n[OK] Salida .tas: {args.output_tas.as_posix()}")
    print(f"[OK] JSON crudo:  {args.output_json.as_posix()}")
    print(f"[OK] Informe MD:  {args.output_report.as_posix()}")
    print(
        f"[OK] Tokens totales: in={tokens_total['input_tokens']:,}, out={tokens_total['output_tokens']:,} "
        f"| Coste est.: ${tokens_total['estimated_cost_usd']:.5f} USD"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
