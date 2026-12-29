"""Esquemas Pydantic v2 compactos (multi-unidad + vivienda/local comercial) para Anthropic Structured Outputs.

Cumplen estrictamente los límites del compilador de gramáticas de `claude-haiku-5-5`:
- `ConfigDict(extra="forbid")` en todos los modelos (`additionalProperties: false`).
- Sin `min_length`, `max_length`, `ge`, `le`, `gt`, `lt`, `pattern` ni `dict` abiertos.
- 0 campos `| None` (`anyOf = 0`, `oneOf = 0`).
- Cada modelo se mantiene compacto (<= ~56 propiedades y <= ~12.5 KB de JSON Schema transformado)
  para evitar el error 400 `The compiled grammar is too large`.
- Normalización tolerante de Enums en `_StrictModel` (código prefijo, etiqueta sufijo o literal).
"""

from __future__ import annotations

import sys
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
if str(OUTPUT_DIR) not in sys.path:
    sys.path.insert(0, str(OUTPUT_DIR))

from tasa_catalogs import (  # noqa: E402
    AireAcondicionadoInforme,
    ContratoArrendamiento,
    DatosAuxEstancias,
    DatosAuxPavimentos,
    EstadoEdificacionUso,
    RegimenProteccionPublica,
    SituacionFueraOrdenacion,
    TipoCalefaccionInforme,
)


def _coerce_enum_value(enum_cls: type[Enum], raw: Any) -> Any:
    """Acepta valor exacto, código prefijo ('CALEF', '01', '[ODC9][A1]'), etiqueta sufijo o nombre de miembro."""
    if not isinstance(raw, str):
        return raw
    s = raw.strip()
    s_up = s.upper()
    for m in enum_cls:
        mv = str(m.value)
        if s == mv or s_up == mv.upper():
            return mv
    for m in enum_cls:
        mv = str(m.value)
        prefix = mv.split(" - ", 1)[0].strip().upper()
        if s_up == prefix or s_up == m.name.upper():
            return mv
    for m in enum_cls:
        mv = str(m.value)
        if " - " in mv:
            suffix = mv.split(" - ", 1)[1].strip().upper()
            if s_up == suffix:
                return mv
    return raw


class _StrictModel(BaseModel):
    """Base estricta con additionalProperties=false y normalización tolerante de Enums."""

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def _normalize_enum_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for fname, finfo in cls.model_fields.items():
            if fname not in out:
                continue
            ann = finfo.annotation
            if isinstance(ann, type) and issubclass(ann, Enum):
                out[fname] = _coerce_enum_value(ann, out[fname])
        return out


class Evidencia(_StrictModel):
    """Referencia a la fuente documental o fotográfica de un dato."""

    campo: str = Field(description="Campo respaldado.")
    fuente: str = Field(description="Nombre exacto del PDF, foto o notas_visita.")
    cita: str = Field(description="Cita breve o detalle observado.")


# ============================================================================
# Enums compactos (claves exactas de resrapid / aevadver / tmp_local / tm_arbol)
# ============================================================================

class RolUnidad(str, Enum):
    """Clasificación jurídica de cada unidad/finca detectada en los documentos."""

    PRINCIPAL = "PRINCIPAL"
    FINCA_INDEPENDIENTE = "FINCA_INDEPENDIENTE"
    ANEJO_VINCULADO = "ANEJO_VINCULADO"


class TipoUnidadDoc(str, Enum):
    """Tipología de la unidad/finca."""

    VIVIENDA = "VIVIENDA"
    LOCAL_COMERCIAL = "LOCAL_COMERCIAL"
    GARAJE = "GARAJE"
    TRASTERO = "TRASTERO"
    ALMACEN = "ALMACEN"


class DerechoPropiedad(str, Enum):
    PLEDO = "PLEDO - Pleno Dominio"
    USUFR = "USUFR - Usufructo"
    NUDAP = "NUDAP - Nuda Propiedad"
    CONCE = "CONCE - Concesión administrativa"
    GANAN = "GANAN - Pleno dominio Gananciales (50%)"


class TipoOcupanteDoc(str, Enum):
    PROPIETARIO = "Propietario"
    ARRENDATARIO = "Arrendatario"
    USUFRUCTUARIO = "Usufructuario"
    PRECARIO = "Precario"
    DESCONOCIDO = "Desconocido"
    VACIO_LIBRE = "Libre / Desocupado"
    OTROS = "Otros"


class CumpleNormativaUrb(str, Enum):
    SI = "1 - Sí"
    NO = "0 - No"
    DUDAS = "3 - Existen dudas"


class CedulaHabitabilidad(str, Enum):
    NO = "00001 - No"
    SI = "00002 - Sí"
    SE_DESCONOCE = "00003 - Se desconoce"


class LicenciaOcupacion(str, Enum):
    CDEHA = "CDEHA - Con cédula de habitabilidad o licencia de primera ocupación"
    SDEHA = "SDEHA - Sin cédula de habitabilidad o licencia de primera ocupación"
    SINLO = "SINLO - Sin Licencia de Obra"
    LONCA = "LONCA - Licencia de obra no caducada"
    LOCAD = "LOCAD - Licencia de obra caducada"
    CLIFU = "CLIFU - Con licencia de funcionamiento"
    SLIFU = "SLIFU - Sin licencia de funcionamiento"


class UsoPrincipalEdificio(str, Enum):
    RESIDENCIAL = "R - Residencial"
    COMERCIAL = "C - Comercial"
    INDUSTRIAL = "I - Industrial"
    OFICINAS = "O - Oficinas"
    TERCIARIO = "T - Terciario / Otros"


class CodigoAdvertenciaAEV(str, Enum):
    ODC9_A1 = "[ODC9][A1] - Sin certificado de eficiencia energética"
    DIF1_A1 = "[DIF1][A1] - Diferencias de superficie o descripción"
    DIF2_A1 = "[DIF2][A1] - Discrepancias de dirección o linderos"
    URB1_A2 = "[URB1][A2] - Situación urbanística pendiente de acreditar"
    ODC2_A1 = "[ODC2][A1] - Falta documentación acreditativa adicional"
    OTR1_A1 = "[OTR1][A1] - Otra advertencia reseñable"


class ClaveInstalacion(str, Enum):
    """Códigos exactos `Concepto.CLACONCE` para `CLAVESUBCA='INSTALA'`."""

    AGUAC = "AGUAC - Agua Caliente"
    CALEF = "CALEF - Calefacción"
    CLIMA = "CLIMA - Climatización"
    FONTA = "FONTA - Fontanería y Aparatos Sanitarios"
    SANEA = "SANEA - Saneamientos"
    PORTE = "PORTE - Portero Automático"
    VIDEO = "VIDEO - Video Portero"
    ASCEN = "ASCEN - Ascensores"
    GAS = "GAS - Gas"
    COMBU = "COMBU - Tipos de Combustible"
    AIREA = "AIREA - Aire acondicionado"
    APSAN = "APSAN - Aparatos sanitarios"
    ACRIS = "ACRIS - Acristalamiento"
    TELEF = "TELEF - Teléfono"
    SEGUR = "SEGUR - Seguridad"
    OTRAS = "OTRAS - Otras"


class ClaveUrbanismo(str, Enum):
    """Códigos exactos `Concepto.CLACONCE` para `CLAVESUBCA='SITURB'`."""

    PLAVI = "PLAVI - Planeamiento vigente"
    FECAP = "FECAP - Fecha de aprobación definitiva"
    CLASI = "CLASI - Clasificación"
    CALIF = "CALIF - Calificación"
    ORAPL = "ORAPL - Ordenanza aplicable"
    OBSGE = "OBSGE - Observaciones generales"
    FUEOR = "FUEOR - Inmueble fuera de ordenación"


class EstadoEdificioActual(str, Enum):
    REHAB_INTEGRAL = "01 - REHABILITACIÓN INTEGRAL"
    REHAB_PARCIAL = "02 - REHABILITACIÓN PARCIAL"
    DE_ORIGEN = "03 - DE ORIGEN"
    NECESITA_REHAB = "04 - NECESITA REHABILITACIÓN"
    PROYECTO = "05 - PROYECTO"
    CONSTRUCCION = "06 - CONSTRUCCIÓN"


class AntiguedadEdificioTramo(str, Enum):
    DE_0_A_1 = "03 - DE 0 A 1 AÑO"
    DE_1_A_2 = "04 - DE 1 A 2 AÑOS"
    DE_2_A_3 = "05 - DE 2 A 3 AÑOS"
    DE_3_A_5 = "06 - DE 3 A 5 AÑOS"
    DE_5_A_10 = "07 - DE 5 A 10 AÑOS"
    DE_10_A_20 = "08 - DE 10 A 20 AÑOS"
    DE_20_A_30 = "09 - DE 20 A 30 AÑOS"
    DE_30_A_50 = "10 - DE 30 A 50 AÑOS"
    DE_50_A_100 = "11 - DE 50 A 100 AÑOS"
    MAS_DE_100 = "12 - MAS DE 100 AÑOS"


class CategoriaCalle(str, Enum):
    PRINCIPAL = "01 - PRINCIPAL"
    SECUNDARIA = "02 - SECUNDARIA"
    TERCER_ORDEN = "03 - TERCER ORDEN"


class TipologiaEdificioMercado(str, Enum):
    MANCE = "MANCE - Bloque entre medianeras, manzana cerrada"
    MANAB = "MANAB - Bloque entre medianeras, manzana abierta"
    BLEXE = "BLEXE - Bloque exento"
    OTROS = "OTROS - No procede / Unifamiliar"


class OrientacionVivienda(str, Enum):
    NOR = "NOR - Norte"
    SUR = "SUR - Sur"
    EST = "EST - Este"
    OES = "OES - Oeste"
    NES = "NES - Noreste"
    NOE = "NOE - Noroeste"
    SES = "SES - Sureste"
    SOE = "SOE - Suroeste"


class AguaCalienteInforme(str, Enum):
    GIN = "GIN - Gas individual"
    EIN = "EIN - Electricidad individual"
    OIN = "OIN - Otro individual"
    GCO = "GCO - Gas comunitario"
    ECO = "ECO - Electricidad comunitario"
    OCO = "OCO - Otro comunitario"
    NOD = "NOD - No dispone"


class ArmariosEmpotrados(str, Enum):
    SI_SIN_ESP = "01 - Sí, sin especificar"
    NO = "02 - No"
    UNO = "03 - Sí, 1 armario"
    DOS = "04 - Sí, 2 armarios"
    TRES = "05 - Sí, 3 armarios"
    CUATRO = "06 - Sí, 4 armarios"
    CINCO = "07 - Sí, 5 armarios"


class NivelHabitabilidad(str, Enum):
    BUENO = "01 - Bueno"
    MEDIO = "02 - Medio"
    BAJO = "03 - Bajo"
    NO_PROCEDE = "04 - No procede"


class CalidadPiso(str, Enum):
    LUJO = "1 - Lujo"
    ALTA = "2 - Alta"
    MEDIA = "3 - Media"
    BAJA = "4 - Baja"


class InteriorExterior(str, Enum):
    INTERIOR = "1 - Interior"
    MIXTO = "2 - Mixto"
    EXTERIOR = "3 - Exterior"


class CalidadCualitativaMercado(str, Enum):
    OPTIM = "OPTIM - Óptima"
    MUYBU = "MUYBU - Muy buena"
    BUENA = "BUENA - Buena"
    NORMA = "NORMA - Media"
    REGUL = "REGUL - Regular"
    MALA = "MALA - Mala"


class EstadoAcondicionamientoLocal(str, Enum):
    """Códigos exactos `uSuperfi.ACONDICION` para local comercial."""

    ACONDICIONADO = "1 - Acondicionado"
    EN_BRUTO = "2 - En bruto"


class NivelPolivalenciaLocal(str, Enum):
    """Códigos exactos `uSuperfi.POLIVAL` para local comercial."""

    ELEVADA = "1 - Elevada"
    MEDIA = "2 - Media"
    ESCASA = "3 - Escasa"


class UbicacionLocal(str, Enum):
    """Códigos exactos `uSuperfi.UBICA` para local comercial."""

    CIU = "CIU - En casco urbano / Ciudad"
    POL = "POL - En polígono / Parque comercial"
    AIS = "AIS - Aislado / Periferia"


class NivelTresGrados(str, Enum):
    """Códigos `01`/`02`/`03` compartidos por `VISIBILLOC`, `ATRACOMLOC`, `ILUMINACIO`."""

    ALTO = "01 - Alto / Bueno"
    MEDIO = "02 - Medio"
    BAJO = "03 - Bajo"


class CalificacionCualitativaActual(str, Enum):
    MB = "MB - Muy Buena"
    BU = "BU - Buena"
    NB = "NB - Normal Buena"
    NM = "NM - Normal Mala"
    MA = "MA - Mala"
    MM = "MM - Muy Mala"


class TendenciaCualitativa(str, Enum):
    AM = "AM - A mejor"
    ES = "ES - Estable"
    AP = "AP - A Peor"


class UbicacionRelativaEntorno(str, Enum):
    ENCIM = "ENCIM - Por encima del nivel medio"
    MEDIO = "MEDIO - Nivel medio"
    DEBAJ = "DEBAJ - Por debajo del nivel medio"


class EvolucionMercadoIdenti1(str, Enum):
    MUY_ALCISTA = "01 - Mercado con tendencia muy alcista"
    ALCISTA = "02 - Mercado con tendencia alcista"
    LIG_ALCISTA = "03 - Mercado con tendencia ligeramente alcista"
    ESTABLE = "04 - Mercado estable"
    BAJISTA = "05 - Mercado con tendencia bajista"
    MUY_BAJISTA = "06 - Mercado con tendencia muy bajista"


class ClasificaDocAdjunto(str, Enum):
    """Subconjunto documental de `CLASIMAGEN` para PDFs adjuntos en `Imagenes.DBF`."""

    DOCRE = "DOCRE"
    CATAS = "CATAS"
    CROQU = "CROQU"
    ESCRT = "ESCRT"
    DOALQ = "DOALQ"
    CEE = "CEE"
    PLAUR = "PLAUR"
    AFEAM = "AFEAM"
    DOCUR = "DOCUR"
    OTROS = "OTROS"


class ClasificaFotoAdjunta(str, Enum):
    """Subconjunto fotográfico de `CLASIMAGEN` para imágenes JPG en `Imagenes.DBF`."""

    FOTPA = "FOTPA"
    FOTOS = "FOTOS"
    FOTOE = "FOTOE"
    FOTOI = "FOTOI"
    FOTOX = "FOTOX"
    PLSIT = "PLSIT"
    CROQU = "CROQU"


class AdjuntoDocSugerido(_StrictModel):
    """Clasificación sugerida de PDF adjunto."""

    archivo: str = Field(description="Nombre exacto del PDF.")
    descri: str = Field(description="Descripción breve.")
    clasifica: ClasificaDocAdjunto = Field(description="Código CLASIMAGEN.")
    unidad_ref: str = Field(description="Unidad asociada o ''.")
    fecha_nota_simple: str = Field(description="Fecha YYYY-MM-DD si DOCRE o ''.")


class AdjuntoFotoSugerido(_StrictModel):
    """Clasificación sugerida de foto adjunta."""

    archivo: str = Field(description="Nombre exacto de la foto.")
    descri: str = Field(description="Descripción breve MAYÚSCULAS.")
    clasifica: ClasificaFotoAdjunta = Field(description="Código CLASIMAGEN.")
    es_portada: bool = Field(description="True solo en 1 foto portada.")
    unidad_ref: str = Field(description="Unidad asociada o ''.")


# ============================================================================
# BLOQUE 1: DOCUMENTAL MULTI-UNIDAD (compacto: <= 55 props, <= 12 KB)
# ============================================================================

class TitularRegistral(_StrictModel):
    """Titular registral para `gDocLegD`."""

    nombre: str = Field(description="Nombre completo o razón social.")
    nif: str = Field(description="DNI/NIE/CIF ('' si no consta).")
    porcentaje: float = Field(description="Porcentaje de participación (0 a 100).")
    derecho: DerechoPropiedad = Field(description="Derecho real inscrito.")
    caracter: str = Field(description="Carácter o título (Privativo, Ganancial, Compraventa; '' si no consta).")


class UnidadDocumental(_StrictModel):
    """Finca o anejo detectado en los PDFs (Nota Simple + Catastro emparejados por finca)."""

    rol: RolUnidad = Field(description="PRINCIPAL, FINCA_INDEPENDIENTE (finca registral propia) o ANEJO_VINCULADO (inseparable de otra unidad).")
    tipo: TipoUnidadDoc = Field(description="VIVIENDA, LOCAL_COMERCIAL, GARAJE, TRASTERO o ALMACEN.")
    nombre_identificativo: str = Field(description="Nombre para Unid.NOMBREUNI (ej. 'Piso 5ºJ', 'Local Comercial', 'Garaje 23', 'Trastero 17').")
    vinculada_a_nombre: str = Field(description="Si rol=ANEJO_VINCULADO, nombre_identificativo de la unidad padre; '' si no es vinculado.")
    finca_registral: str = Field(description="Nº finca registral propia o padre si anejo ('' si no consta).")
    datos_inscripcion: str = Field(description="Formato 'tomo/libro/folio/inscripcion' (ej. '1234/56/78/4'; '' si no consta).")
    cru_idufir: str = Field(description="CRU / IDUFIR de 14 dígitos ('' si no consta).")
    planta: str = Field(description="Planta (ej. '1', 'BAJO', 'Sótano', 'Bajo Cubierta'; '' si no consta).")
    puerta: str = Field(description="Puerta/número (ej. 'A', '23', '17'; '' si no consta).")
    referencia_catastral_20: str = Field(description="Ref. catastral de 20 chars sin espacios ('' si no consta).")
    superficie_util_registral_m2: float = Field(description="Sup. útil registral m² (0.0 si no consta).")
    superficie_construida_registral_m2: float = Field(description="Sup. construida registral m² (0.0 si no consta).")
    superficie_construida_catastral_m2: float = Field(description="Sup. construida privativa Catastro m² (0.0 si no consta).")
    superficie_construida_ppcc_catastral_m2: float = Field(description="Sup. construida con pp.cc. Catastro m² (0.0 si no consta).")
    valor_catastral_eur: float = Field(description="Valor catastral en euros si consta en IBI/Catastro (0.0 si no consta).")
    titulares_propios: list[TitularRegistral] = Field(description="Solo si esta finca tiene titulares distintos a los generales; [] si comparte.")


class AdvertenciaDetectada(_StrictModel):
    """Advertencia documental para `Adverten.DBF`."""

    codigo_aev: CodigoAdvertenciaAEV = Field(description="Código AEV aplicable.")
    detalle_ampliado: str = Field(description="Motivo breve en español técnico.")


class ConceptoUrbanistico(_StrictModel):
    """Fila de Situación Urbanística para `Concepto.DBF` (`CLAVESUBCA='SITURB'`)."""

    codigo: ClaveUrbanismo = Field(description="Código CLACONCE urbanístico (PLAVI, FECAP, CLASI, CALIF, ORAPL, OBSGE, FUEOR).")
    descripcion: str = Field(description="Descripción técnica extraída de la ordenanza o planeamiento.")


class BloqueDocumental(_StrictModel):
    """Bloque 1 multi-unidad: todas las fincas registrales/catastrales, titulares, arrendamiento, cargas y urbanismo."""

    registro_propiedad_nombre: str = Field(description="Nombre del Registro de la Propiedad ('' si no consta).")
    fecha_nota_simple: str = Field(description="Fecha Nota Simple YYYY-MM-DD ('' si no consta).")
    fecha_consulta_catastro: str = Field(description="Fecha consulta catastral YYYY-MM-DD ('' si no consta).")
    uso_principal: UsoPrincipalEdificio = Field(description="Uso principal del inmueble/edificio.")
    estado_edificacion: EstadoEdificacionUso = Field(description="Estado de la edificación.")
    anio_construccion: int = Field(description="Año de construcción (0 si no consta).")
    coordenadas_gps: str = Field(description="Coordenadas WGS84 'lat, lon' ('' si no consta).")

    titulares: list[TitularRegistral] = Field(description="Titulares registrales generales.")
    unidades: list[UnidadDocumental] = Field(
        description="Todas las fincas/unidades emparejando Nota Simple + Catastro: 1 PRINCIPAL + cada FINCA_INDEPENDIENTE y ANEJO_VINCULADO."
    )

    cedula_habitabilidad: CedulaHabitabilidad = Field(description="Cédula de habitabilidad o licencia de primera ocupación.")
    tipo_ocupante: TipoOcupanteDoc = Field(description="Ocupante actual.")
    contrato_arrendamiento: ContratoArrendamiento = Field(description="Contrato de arrendamiento.")
    renta_mensual_eur: float = Field(description="Renta mensual EUR si arrendado (0.0 si no).")
    gastos_mensuales_eur: float = Field(description="Gastos mensuales EUR propietario si constan (0.0 si no).")
    periodo_arrendamiento: str = Field(description="Fechas contrato 'YYYY-MM-DD a YYYY-MM-DD' ('' si no aplica).")
    nif_arrendatario: str = Field(description="NIF/CIF arrendatario ('' si no aplica).")

    cumple_normativa_urbanistica: CumpleNormativaUrb = Field(description="Adecuación a normativa urbanística.")
    fuera_ordenacion: SituacionFueraOrdenacion = Field(description="Situación fuera de ordenación.")
    uso_actual_autorizado: bool = Field(description="True si el uso actual está autorizado urbanísticamente.")
    fuera_suelo_urbano: bool = Field(description="True si se sitúa fuera de suelo urbano.")
    licencia_ocupacion: LicenciaOcupacion = Field(description="Situación de licencia/cédula/funcionamiento.")
    regimen_proteccion_publica: RegimenProteccionPublica = Field(description="Régimen VPO/VPP o libre.")
    tiene_cargas: bool = Field(description="True si constan cargas registrales o afecciones.")
    descripcion_cargas_y_vpo: str = Field(description="Resumen de cargas, afecciones y VPO/VPP para GDocLeg.OTRASCARDL / dCargas.")
    advertencias_aev: list[AdvertenciaDetectada] = Field(description="Advertencias AEV.")
    situacion_urbanistica: list[ConceptoUrbanistico] = Field(
        description="Situación urbanística para Concepto.DBF (CLAVESUBCA='SITURB')."
    )
    adjuntos_docs: list[AdjuntoDocSugerido] = Field(description="PDFs para Imagenes.DBF.")
    evidencias: list[Evidencia] = Field(description="Citas a PDFs.")


# ============================================================================
# BLOQUE 2: INSPECCIÓN VISUAL — SUBMODELOS COMPARTIDOS
# ============================================================================

class InstalacionItem(_StrictModel):
    """Fila de Instalación Específica para `Concepto.DBF` (`CLAVESUBCA='INSTALA'`)."""

    codigo: ClaveInstalacion = Field(description="Código CLACONCE de la instalación.")
    descripcion: str = Field(description="Descripción concisa en español técnico.")


class EstanciaDetalle(_StrictModel):
    """Estancia o dependencia de una planta para `dDistri.DBF`."""

    estancia: DatosAuxEstancias = Field(description="Categoría estándar TASA.")
    nombre_estancia_texto: str = Field(description="Nombre corto (ej. 'Salón Comedor', 'Zona Atención', 'Almacén', 'Aseo').")
    pavimentos: DatosAuxPavimentos = Field(description="Pavimento principal observado.")
    paredes: str = Field(description="Acabado de paredes.")
    techos: str = Field(description="Acabado de techos.")
    superficie_m2: float = Field(description="Superficie estimada en m² (0.0 si no se mide).")
    num_estancias: int = Field(description="Número de estancias de este tipo.")


class PlantaDistribucion(_StrictModel):
    """Planta de distribución para `SDISTRI.DBF`."""

    planta: str = Field(description="Nombre de la planta (ej. 'Planta Tercera', 'Planta Baja').")
    descripcion_planta: str = Field(description="Descripción corrida de la distribución.")
    estancias: list[EstanciaDetalle] = Field(description="Estancias en esta planta.")


# ============================================================================
# BLOQUE 2A: INSPECCIÓN VIVIENDA (compacto: ~49 props, ~10.5 KB)
# ============================================================================

class InspeccionVivienda(_StrictModel):
    """Bloque 2 (perfil VIVIENDA): inspección física, instalaciones específicas y distribución."""

    anio_construccion_estimado: int = Field(description="Año construcción estimado (0 si no se observa).")
    num_ascensores: int = Field(description="Número de ascensores (0 si no dispone).")
    plantas_sobre_rasante: int = Field(description="Plantas sobre rasante (0 si no se aprecia).")
    plantas_bajo_rasante: int = Field(description="Plantas bajo rasante (0 si no se aprecia).")
    estado_edificio_actual: EstadoEdificioActual = Field(description="Estado constructivo actual.")
    antiguedad_tramo: AntiguedadEdificioTramo = Field(description="Tramo de antigüedad.")
    categoria_calle: CategoriaCalle = Field(description="Categoría del vial.")
    fachada_protegida: bool = Field(description="True si fachada protegida.")
    tipologia_edificio: TipologiaEdificioMercado = Field(description="Tipología edificatoria.")
    tiene_piscina: bool = Field(description="True si piscina comunitaria.")
    tiene_zona_verde: bool = Field(description="True si zonas verdes comunitarias.")
    descripcion_edificio: str = Field(description="Descripción técnica del edificio (gEdifici.EDIDESCRIP) en 3 párrafos separados por salto de línea (sin numeración): 1) tipología, plantas, usos, portal/ascensor/escalera; 2) estado y acabados del portal y portero/videoportero; 3) inmueble objeto del informe (planta/puerta) y anejos/unidades valoradas conjuntamente.")
    materiales_constructivos: str = Field(description="Resumen observado de cimentación, estructura, cubierta, fachada, carpintería exterior e interior.")
    situacion_conservacion_obra: str = Field(description="Conservación de acabados/instalaciones (gObra.SITACTUAL).")

    visita_interior_realizada: bool = Field(description="True si hubo visita interior.")
    superficie_util_visita_m2: float = Field(description="Sup. útil indicada en notas_visita (0.0 si no consta).")
    num_dormitorios: int = Field(description="Número de dormitorios.")
    num_banos: int = Field(description="Número de baños/aseos.")
    altura_planta_num: int = Field(description="Altura numérica de planta (0 bajo, 1 primero...).")
    orientacion: OrientacionVivienda = Field(description="Orientación predominante.")
    tipo_calefaccion: TipoCalefaccionInforme = Field(description="Sistema de calefacción.")
    agua_caliente: AguaCalienteInforme = Field(description="Sistema de agua caliente.")
    aire_acondicionado: AireAcondicionadoInforme = Field(description="Aire acondicionado.")
    cocina_equipada: bool = Field(description="True si cocina amueblada/equipada.")
    armarios_empotrados: ArmariosEmpotrados = Field(description="Armarios empotrados.")
    puerta_seguridad: bool = Field(description="True si puerta blindada/acorazada.")
    alarma: bool = Field(description="True si tiene alarma.")
    tendedero: bool = Field(description="True si tiene tendedero/lavadero.")
    habitabilidad: NivelHabitabilidad = Field(description="Nivel de habitabilidad.")
    calidad_piso: CalidadPiso = Field(description="Nivel de calidades interiores.")
    interior_exterior: InteriorExterior = Field(description="Interior, mixto o exterior.")
    luminosidad: CalidadCualitativaMercado = Field(description="Luminosidad natural.")
    ubicacion_cualitativa: CalidadCualitativaMercado = Field(description="Ubicación cualitativa.")
    descripcion_climatizacion: str = Field(description="Etiqueta breve para gClimati.DESCRIPCIO.")

    instalaciones_especificas: list[InstalacionItem] = Field(description="Instalaciones para Concepto.DBF (CLAVESUBCA='INSTALA').")
    plantas_distribucion: list[PlantaDistribucion] = Field(description="Plantas y estancias.")
    adjuntos_fotos: list[AdjuntoFotoSugerido] = Field(description="Fotos para Imagenes.DBF.")
    evidencias: list[Evidencia] = Field(description="Citas a fotos o notas_visita.")


# Alias retrocompatible
BloqueInspeccion = InspeccionVivienda


# ============================================================================
# BLOQUE 2B: INSPECCIÓN LOCAL COMERCIAL (compacto: <= 55 props, <= 12 KB)
# ============================================================================

class InspeccionLocalComercial(_StrictModel):
    """Bloque 2 (perfil LOCAL_COMERCIAL): fachada, escaparate, geometría, acondicionamiento, actividad e instalaciones."""

    plantas_sobre_rasante: int = Field(description="Plantas sobre rasante del edificio (0 si no se aprecia).")
    estado_edificio_actual: EstadoEdificioActual = Field(description="Estado constructivo del edificio.")
    antiguedad_tramo: AntiguedadEdificioTramo = Field(description="Tramo de antigüedad del edificio.")
    categoria_calle: CategoriaCalle = Field(description="Categoría comercial del vial.")
    tipologia_edificio: TipologiaEdificioMercado = Field(description="Tipología edificatoria.")
    descripcion_edificio: str = Field(description="Descripción técnica del edificio (gEdifici.EDIDESCRIP) en 3 párrafos separados por salto de línea (sin numeración): 1) tipología, plantas, usos, portal/ascensor/escalera; 2) estado y acabados del portal y portero/videoportero; 3) inmueble objeto del informe (planta/puerta) y anejos/unidades valoradas conjuntamente.")
    materiales_constructivos: str = Field(description="Cimentación, estructura, cubierta, fachada y carpinterías.")
    situacion_conservacion_obra: str = Field(description="Estado de conservación interior del local (gObra.SITACTUAL).")

    visita_interior_realizada: bool = Field(description="True si hubo visita interior.")
    superficie_util_visita_m2: float = Field(description="Sup. útil medida en visita (0.0 si no consta).")
    acceso_directo_calle: bool = Field(description="True si acceso directo calle (LOCALACCDI).")
    longitud_fachada_calle_m: float = Field(description="Fachada/escaparate principal en m (LONGCALLE; 0.0 si no consta).")
    longitud_fachada_lateral_m: float = Field(description="Fachada lateral/esquina en m (LONGLATERA; 0.0 si no aplica).")
    fondo_m: float = Field(description="Fondo medio en m (LONGFONDO; 0.0 si no consta).")
    altura_libre_m: float = Field(description="Altura libre suelo-techo en m (ALTURALIBR; 0.0 si no consta).")
    luz_libre_m: float = Field(description="Luz libre entre pilares en m (LUZLIBRE; 0.0 si no consta).")
    superficie_planta_baja_m2: float = Field(description="Sup. en planta baja en m² (PLANTABAJA; 0.0 si no consta).")
    estado_acondicionamiento: EstadoAcondicionamientoLocal = Field(description="Acondicionado o En bruto (ACONDICION).")
    polivalencia: NivelPolivalenciaLocal = Field(description="Polivalencia comercial (POLIVAL).")
    es_divisible: bool = Field(description="True si divisible (DIVISIBILI).")
    espacio_diafano: bool = Field(description="True si diáfano (ESPDIAFANO).")
    salida_humos: bool = Field(description="True si salida de humos (SALHUMOLOC).")
    acceso_mercancias: bool = Field(description="True si acceso mercancías (ACCESMERCA).")
    ubicacion_local: UbicacionLocal = Field(description="Entorno comercial (UBICA).")
    visibilidad_comercial: NivelTresGrados = Field(description="Visibilidad comercial (VISIBILLOC).")
    atractivo_comercial: NivelTresGrados = Field(description="Atractivo comercial (ATRACOMLOC).")

    tiene_licencia_actividad: bool = Field(description="True si licencia actividad (LICENACTIV).")
    codigo_actividad_cnae: str = Field(description="Código CNAE corto (ej. '960'; '' si sin actividad).")
    falso_techo: bool = Field(description="True si falso techo (FALSOTECHO).")
    iluminacion: NivelTresGrados = Field(description="Iluminación local (ILUMINACIO).")
    calidad_acabados: CalidadCualitativaMercado = Field(description="Calidad acabados (CALIDADCON/ACABADOS).")
    tipo_calefaccion: TipoCalefaccionInforme = Field(description="Sistema de calefacción.")
    aire_acondicionado: AireAcondicionadoInforme = Field(description="Climatización/aire acondicionado.")
    caracteristicas_comerciales: str = Field(description="Resumen de escaparate, fachada, actividad y desniveles (CarViv.CARCOMERCI).")

    instalaciones_especificas: list[InstalacionItem] = Field(description="Instalaciones para Concepto.DBF (CLAVESUBCA='INSTALA').")
    plantas_distribucion: list[PlantaDistribucion] = Field(description="Plantas y dependencias.")
    adjuntos_fotos: list[AdjuntoFotoSugerido] = Field(description="Fotos para Imagenes.DBF.")
    evidencias: list[Evidencia] = Field(description="Citas a fotos o notas_visita.")


# ============================================================================
# BLOQUE 3A: TABULADO COMPLETO TNT (ultra-ligero: 2 objetos, 7 props, ~1.2 KB)
# ============================================================================

class RespuestaTabulada(_StrictModel):
    """Una fila validada contra `tm_arbol.json` para `tmRespu.DBF`."""

    tmindiceid: str = Field(description="Código de 4 dígitos: '0155', '0201', '0205', '0715' o '1255'.")
    tmseccioid: int = Field(description="ID numérico de sección.")
    tmobjetoid: int = Field(description="ID numérico de objeto/pregunta.")
    tmresrapid: int = Field(description="ID numérico exacto de la respuesta elegida del catálogo.")
    tmadicion: str = Field(description="Texto adicional (solo para población 0155/2/1; '' en el resto).")


class BloqueTabulado(_StrictModel):
    """Selección completa de todas las filas activas de `tmRespu` (56 en vivienda, 59 en local comercial) en modo TNT."""

    respuestas: list[RespuestaTabulada] = Field(
        description="Lista completa con exactamente una respuesta por cada (tmindiceid, tmseccioid, tmobjetoid) del catálogo adjunto."
    )
    poblacion_resumen: str = Field(description="Frase breve de población de derecho del municipio para LocEnt.NUMHAB.")


# ============================================================================
# BLOQUE 3B: REDACCIÓN TÉCNICA ECO/805/2003 (ultra-compacto: 2 objetos, 20 props)
# ============================================================================

class BloqueRedaccion(_StrictModel):
    """Bloque de redacción técnica ECO/805/2003 y calificaciones cualitativas (TNT y TN)."""

    calificacion_barrio_actual: CalificacionCualitativaActual = Field(description="Informes.CALIBARACT.")
    calificacion_barrio_tendencia: TendenciaCualitativa = Field(description="Informes.CALIBARTEN.")
    calificacion_edificio_actual: CalificacionCualitativaActual = Field(description="Informes.CALIEDIACT.")
    calificacion_edificio_tendencia: TendenciaCualitativa = Field(description="Informes.CALIEDITEN.")
    situacion_mercado_actual: CalificacionCualitativaActual = Field(description="uInforme.SITMERACTU.")
    situacion_mercado_tendencia: TendenciaCualitativa = Field(description="uInforme.SITMERTEND.")
    ubicacion_relativa_entorno: UbicacionRelativaEntorno = Field(description="uInforme.UBICARELAT.")
    evolucion_mercado: EvolucionMercadoIdenti1 = Field(description="Identi1.EVOMERCADO.")

    emplazamiento_y_linderos: str = Field(description="Comprobación de emplazamiento y linderos (Identif/gEdifici.EMPLAZAMI). Si la referencia catastral figura en la Nota Simple y coincide con la ficha catastral, concluir que el inmueble queda correctamente identificado.")
    ampliacion_localizacion: str = Field(description="Ampliación de localización y coherencia catastral/registral (Identif.AMPLIALOCA).")
    descripcion_entorno_libre: str = Field(description="Descripción de entorno, localidad, infraestructuras y comunicaciones (LocEnt.CRECPOB y texto libre TN).")
    descripcion_mercado_libre: str = Field(description="Análisis de oferta, demanda y expectativas del mercado local (texto libre TN).")
    observaciones_superficies: str = Field(description="Justificación técnica ECO/805/2003 de superficies, unidades y anejos (Observ.OBSERSUPER).")
    juicio_critico: str = Field(description="Juicio crítico técnico ECO/805/2003 (Observ.JUICRITICO).")
    resumen_advertencias: str = Field(description="Resumen de advertencias y limitaciones (Observ.OBSALERTA).")
    observaciones_mercado_alquiler: str = Field(description="Análisis breve del mercado de alquiler, ocupación y rentabilidad (Observ.OBSMERALQU).")
    evidencias: list[Evidencia] = Field(description="Referencias a campos de bloques previos.")
