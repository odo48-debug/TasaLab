"""Catálogos maestros de TASA en Pydantic v2 listos para Structured Outputs de LLMs.

Archivo generado automáticamente por `./scripts/build_pydantic_catalogs.py` a partir de `./snap_1`
(Visual FoxPro, codificación cp1252, solo registros activos).

- Cada Enum hereda de `(str, Enum)` y usa el formato `"<CODIGO> - <DESCRIPCION>"` para que el LLM
  elija por significado semántico en español.
- `TASA_RAW_CODE_MAP` y `to_tasa_code()` traducen cualquier miembro de Enum de vuelta al código
  exacto original de Visual FoxPro (respetando tipo `int`/`str` y ancho/padding `C(n)`).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TipoInstrumento(str, Enum):
    """Tipo de instrumento de tasación (Partes, Edificios, Terrenos, Fincas Rústicas, Otras)."""

    COD_1_PARTES = '1 - PARTES'
    COD_2_EDIFICIOS = '2 - EDIFICIOS'
    COD_3_TERRENOS = '3 - TERRENOS'
    COD_4_FINCAS_RUSTICAS = '4 - FINCAS RUSTICAS'
    COD_5_OTRAS_TASACIONES = '5 - OTRAS TASACIONES'


class TipoCalle(str, Enum):
    """Abreviaturas y tipos de calle en TASA."""

    CL_CALLE = 'Cl - CALLE'
    AV_AVENIDA = 'Av - AVENIDA'
    PL_PLAZA = 'Pl - PLAZA'
    PO_PASEO = 'Po - PASEO'
    TRV_TRAVESIA = 'Trv - TRAVESÍA'
    GV_GRAN_VIA = 'Gv - GRAN VÍA'
    VIA = 'Via - VÍA'
    PJE_PASAJE = 'Pje - PASAJE'
    CO_CAMINO = 'Co - CAMINO'
    CA_CARRETERA = 'Ca - CARRETERA'
    BO_BARRIO = 'Bo - BARRIO'
    COL_COLONIA = 'Col - COLONIA'
    GTA_GLORIETA = 'Gta - GLORIETA'
    URB_URBANIZ = 'Urb. - URBANIZ.'
    CLLJ_CALLEJON = 'Cllj - CALLEJÓN'
    PBDO_POBLADO = 'Pbdo - POBLADO'


class TipoViaCatastro(str, Enum):
    """Tipos de vía normalizados Catastro/INE (UT06). Duplicado RA resuelto a RAMAL (estándar DGC/INE)."""

    AC_ACCESO = 'AC - ACCESO'
    AL_ALAMEDA = 'AL - ALAMEDA'
    AP_APARTAMENTOS = 'AP - APARTAMENTOS'
    AV_AVENIDA = 'AV - AVENIDA'
    BA_BARRIADA = 'BA - BARRIADA'
    BJ_BAJADA = 'BJ - BAJADA'
    BO_BARRIO = 'BO - BARRIO'
    CL_CALLE = 'CL - CALLE'
    CM_CAMINO = 'CM - CAMINO'
    CN_CANTON = 'CN - CANTON'
    CO_CALLEJON = 'CO - CALLEJON'
    CP_CAMPA = 'CP - CAMPA'
    CR_CARRETERA = 'CR - CARRETERA'
    CS_CASERIO = 'CS - CASERIO'
    CT_CUESTA = 'CT - CUESTA'
    CZ_CALZADA = 'CZ - CALZADA'
    EC_ESCALINATA = 'EC - ESCALINATA'
    EN_ENSANCHE = 'EN - ENSANCHE'
    ES_ESTRADA = 'ES - ESTRADA'
    EX_EXPLANADA = 'EX - EXPLANADA'
    FA_FALDA = 'FA - FALDA'
    GP_GRUPO = 'GP - GRUPO'
    JD_JARDIN = 'JD - JARDIN'
    LU_LUGAR = 'LU - LUGAR'
    MC_MERCADO = 'MC - MERCADO'
    ML_MUELLE = 'ML - MUELLE'
    MO_MONTE = 'MO - MONTE'
    PB_POBLADO = 'PB - POBLADO'
    PC_PARTICULAR = 'PC - PARTICULAR'
    PE_PARQUE = 'PE - PARQUE'
    PO_POLIGONO = 'PO - POLIGONO'
    PJ_PARAJE = 'PJ - PARAJE'
    PL_PLAZUELA = 'PL - PLAZUELA'
    PR_PROLONGACION = 'PR - PROLONGACION'
    PS_PASEO = 'PS - PASEO'
    PT_PUENTE = 'PT - PUENTE'
    PZ_PLAZA = 'PZ - PLAZA'
    RA_RAMAL = 'RA - RAMAL'
    RO_RONDA = 'RO - RONDA'
    RR_RIBERA = 'RR - RIBERA'
    SE_SENDERO = 'SE - SENDERO'
    SU_SUBIDA = 'SU - SUBIDA'
    TR_TRAVESIA = 'TR - TRAVESIA'
    UR_URBANIZACION = 'UR - URBANIZACION'
    VC_VIADUCTO = 'VC - VIADUCTO'
    VE_VEGA = 'VE - VEGA'


class GrupoFinalidad(str, Enum):
    """Grupos de finalidad de la tasación (Orden ECO)."""

    A_FINALIDAD_DEL_GRUPO_A = 'A - Finalidad del Grupo A'
    B_FINALIDAD_DEL_GRUPO_B = 'B - Finalidad del Grupo B'
    C_FINALIDAD_DEL_GRUPO_C = 'C - Finalidad del Grupo C'
    D_FINALIDAD_DEL_GRUPO_D = 'D - Finalidad del Grupo D'
    E_OTRAS_FINALIDADES = 'E - Otras finalidades'


class DisposicionObra(str, Enum):
    """Fases / disposiciones de obra en promociones o certificaciones."""

    COD_1_CIMENTACION_Y_ESTRUCTURA_N_R = '1 - Cimentación y Estructura N/R'
    COD_2_ESTRUCTRUA_TERMINADA = '2 - Estructrua Terminada'
    COD_3_ALBANILERIA_Y_CUBIERTAS = '3 - Albañilería y Cubiertas'
    COD_4_INSTALACIONES_Y_ACABADOS = '4 - Instalaciones y acabados'
    COD_5_TERMINACIONES_Y_C_F_OBRA = '5 - Terminaciones y C.F. Obra'
    COD_0_SIN_DESCRIPCION = '0 - (Sin descripción)'


class TipoGastoConstruccion(str, Enum):
    """Conceptos maestros de gastos de construcción y promoción inmobiliaria."""

    COD_1_DEMOLICIONES = '1 - Demoliciones'
    COD_2_COSTES_DE_URBANIZACION = '2 - Costes de urbanización'
    COD_4_COSTES_CONSTRUCCION = '4 - Costes construcción'
    COD_5_GASTOS_CONSTRUCCION = '5 - Gastos construcción'
    COD_6_COSTES_DE_COMERCIALIZACION = '6 - Costes de comercialización'
    COD_7_COSTES_FINANCIEROS = '7 - Costes financieros'
    COD_8_OTROS = '8 - Otros'
    COD_9_GASTOS_GENERALES = '9 - GASTOS GENERALES'
    COD_21_CUSTOS_DEMOLICOES = '21 - Custos Demolições'
    COD_22_CUSTOS_DE_URBANIZACAO = '22 - Custos de urbanização'
    COD_24_CUSTOS_CONSTRUCAO = '24 - Custos construção'
    COD_25_ENCARGOS_CONSTRUCAO = '25 - Encargos construção'
    COD_26_ENCARGOS_DE_COMERCIALIZACAO = '26 - Encargos de comercialização'
    COD_28_OUTROS = '28 - Outros'
    COD_29_DIVERSOS = '29 - Diversos'
    COD_30_CUSTOS_DIVERSOS = '30 - Custos Diversos'
    COD_40_FORMALIZACION_SUELO = '40 - Formalización suelo'
    COD_41_FORMALIZACION_OBRA_NUEVA = '41 - Formalización obra nueva'
    COD_42_FORMALIZACION_D_H = '42 - Formalización D.H.'
    COD_43_FORMALIZACION_FINAL_DE_OBRA = '43 - Formalización final de obra'
    COD_45_LICENCIAS_Y_TASAS = '45 - Licencias y Tasas'
    COD_46_SEGUROS_E_INSPECCIONES = '46 - Seguros e inspecciones'
    COD_47_PROYECTO_DE_COMPENSACION = '47 - Proyecto de compensación'
    COD_48_PAU = '48 - PAU'
    COD_49_PLAN_PARCIAL = '49 - Plan Parcial'
    COD_50_PLAN_ESPECIAL = '50 - Plan Especial'
    COD_51_ESTUDIO_DE_DETALLE = '51 - Estudio de detalle'
    COD_52_PROYECTO_DE_URBANIZACION = '52 - Proyecto de urbanización'
    COD_53_ADMINISTRACION = '53 - Administración'
    COD_54_COMERCIALIZACION = '54 - Comercialización'
    COD_55_HONORARIOS_TECNICOS = '55 - Honorarios técnicos'
    COD_56_HONORARIOS_DIRECCION_DE_OBRA = '56 - Honorarios Dirección de Obra'
    COD_57_FORMALIZACION = '57 - Formalización'
    COD_58_PROYECTOS_EDIFICACION = '58 - Proyectos edificación'
    COD_59_RESTO_DE_GASTOS = '59 - Resto de gastos'
    COD_60_COMERCIALIZACION = '60 - Comercialización'
    COD_61_COSTE_PLANEAMIENTO_Y_GESTION = '61 - Coste planeamiento y gestión'
    COD_62_PROYECTO_DE_URBANIZACION = '62 - Proyecto de urbanización'
    COD_63_INDEMNIZACIONES = '63 - Indemnizaciones'
    COD_64_DEMOLIC_VUELOS_INCOMPATIBLES = '64 - Demolic. vuelos incompatibles'
    COD_65_OBRAS_EXTER_Y_COMPLEMENTARIAS = '65 - Obras exter. y complementarias'
    COD_66_DIR_FACULTATIVA_OBRAS_URBANIZ = '66 - Dir. facultativa obras urbaniz'
    COD_67_CARGA_URBANISTICA_INSCRITA = '67 - Carga urbanística inscrita'
    COD_68_CONSERVACION = '68 - Conservación'
    COD_69_COSTES_DE_TRANSFORMACION = '69 - Costes de transformación'
    COD_70_PLANEAMIENTO_Y_GESTION = '70 - Planeamiento y gestión'
    COD_71_CARGAS_Y_O_COSTES_PREVIOS = '71 - Cargas y/o costes previos'
    COD_100_INGRESOS_FINANCIEROS = '100 - Ingresos financieros'
    COD_72_COMISION_POR_ESTUDIO = '72 - Comisión por estudio'
    COD_73_INTERESES_DEL_CREDITO = '73 - Intereses del crédito'


class TipoValoracionRustica(str, Enum):
    """Modalidades de valoración de fincas rústicas."""

    COD_1_POR_RENDIMIENTO = '1 - Por rendimiento'
    COD_2_TOTAL_HA = '2 - Total / Ha'
    COD_3_TOTAL = '3 - Total'


class CoeficienteHomogeneizacion(str, Enum):
    """Criterios y coeficientes correctores de homogeneización (KE)."""

    ALTURA = 'ALTURA - Altura'
    COD_53ANTIGUED_ANTIGUEDAD_ESTIMADA = '53ANTIGUED - Antigüedad estimada'
    ASCENSOR_ASCENSORES = 'ASCENSOR - Ascensores'
    COD_53CALCON_CALIDAD_DE_CONSTRUCCION = '53CALCON - Calidad de Construcción'
    SUPER_SUPERFICIE = 'SUPER - Superficie'
    EXTERIOR = 'EXTERIOR - Exterior'
    COD_53FACAMB_FACTOR_AMBIENTAL = '53FACAMB - Factor ambiental'
    COD_53FACHADA_FACHADA = '53FACHADA - Fachada'
    REGULAR_PLANTA_REGULAR = 'REGULAR - Planta Regular'
    ALT_LIB_ALTURA_LIBRE = 'ALT_LIB - Altura libre'
    COD_53USODES_USO_DESTINO = '53USODES - Uso destino'
    COD_53ACCESIB_ACCESIBILIDAD = '53ACCESIB - Accesibilidad'
    COD_53CLASCOM_CLASIFICACION_COMERCIAL = '53CLASCOM - Clasificación Comercial'
    COD_53VISIB_VISIBILIDAD = '53VISIB - Visibilidad'
    COD_53POLIV_POLIVALENCIA = '53POLIV - Polivalencia'
    TIP_OFE_TIPO_DE_OFERTA = 'TIP_OFE - Tipo de Oferta'
    SUP_PAR_SUPERFICIE_DE_LA_PARCELA = 'SUP_PAR - Superficie de la Parcela'
    COD_53ACABADOS_SUMA_DE_ACABADOS = '53ACABADOS - Suma de acabados'
    LUZ_MAX_LUZ_MAXIMA = 'LUZ_MAX - Luz Máxima'
    COD_53COMTER_PROXIMIDAD_CENTROS_DE_COMUNICACION_DE_TE = '53COMTER - Proximidad centros de comunicación de terrenos'
    COD_53TIPENT_TIPO_DE_ENTORNO = '53TIPENT - Tipo de entorno'
    COD_53INFRAES_INFRAESTRUCTURAS = '53INFRAES - Infraestructuras'
    PARC_MIN_PARCELA_MINIMA = 'PARC_MIN - Parcela mínima'
    COD_53TOPOGRAF_TOPOGRAFIA = '53TOPOGRAF - Topografía'
    COD_53MORFOLOG_MORFOLOGIA = '53MORFOLOG - Morfología'
    VACIO_COEFICIENTE_DE_PLANTA = '(vacío) - Coeficiente de planta'
    VACIO_SUPERFICIE = '(vacío) - Superficie'
    VACIO_ANTIGUEDAD_CONSERVACION = '(vacío) - Antigüedad-Conservación'
    VACIO_PROGRAMA = '(vacío) - Programa'
    VACIO_UBICACION = '(vacío) - Ubicación'
    VACIO_CONSERVACION = '(vacío) - Conservación'
    VACIO_CALIDAD = '(vacío) - Calidad'
    VACIO_ASCENSOR = '(vacío) - Ascensor'
    VACIO_REL_SUP_CCC_UTIL = '(vacío) - Rel. Sup CCC / Util'
    VACIO_OTROS = '(vacío) - Otros'
    VACIO_REL_SUP_CCC_SUP_PARCELA = '(vacío) - Rel. Sup CCC / Sup. Parcela'
    VACIO_CTF = '(vacío) - CTF'


class TipoIncidencia(str, Enum):
    """Tipos de incidencia en expedientes de tasación."""

    COD_01_FALTA_DOCUMENTACION_LEGAL = '01 - FALTA DOCUMENTACION LEGAL'
    COD_02_FALTA_DOCUMENTACION_GRAFICA = '02 - FALTA DOCUMENTACION GRÁFICA'
    COD_03_FALTA_DOCUMENTACION_URBANISTICA = '03 - FALTA DOCUMENTACION URBANÍSTICA'
    COD_04_DEJADO_MENSAJE_EN_CONTESTADOR = '04 - DEJADO MENSAJE EN CONTESTADOR'
    COD_05_DEJADO_MENSAJE_EN_SUCURSAL = '05 - DEJADO MENSAJE EN SUCURSAL'
    COD_06_DEJADO_MENSAJE_EN_TELEFONO_DE_CONTACTO = '06 - DEJADO MENSAJE EN TELEFONO DE CONTACTO'
    COD_07_DIA_DE_VISITA_POSTERGADO_A_SOLICITUD = '07 - DIA DE VISITA POSTERGADO A SOLICITUD DE PERSONA DE CONTACTO'
    COD_08_IMPOSIBLE_CONTACTO_TELEFONICO = '08 - IMPOSIBLE CONTACTO TELEFÓNICO'
    COD_09_PENDIENTE_DE_RECIBIR_RESPUESTA = '09 - PENDIENTE DE RECIBIR RESPUESTA'
    COD_10_NO_CONTESTAN_EN_TELEFONO_DE_CONTACTO = '10 - NO CONTESTAN EN TELEFONO DE CONTACTO'
    COD_11_DAR_DE_ALTA_CON_FECHA = '11 - DAR DE ALTA CON FECHA'
    COD_12_ANULADA_SEGUN_SOLICITANTES = '12 - ANULADA SEGUN SOLICITANTES'
    COD_20_NO_REALIZABLE_POR_TASA = '20 - NO REALIZABLE POR TASA'
    COD_99_OTROS = '99 - OTROS'


class TerritorialBancaria(str, Enum):
    """Direcciones territoriales bancarias."""

    COD_1_ANDALUCIA = '1 - ANDALUCIA'
    COD_2_ARAGON_NAVARRA_LA_RIOJA = '2 - ARAGON / NAVARRA / LA RIOJA'
    COD_3_CANARIAS = '3 - CANARIAS'
    COD_4_CANTABRIA_ASTURIAS = '4 - CANTABRIA / ASTURIAS'
    COD_5_CASTILLA_LA_MANCHA_EXTREMADURA = '5 - CASTILLA LA MANCHA / EXTREMADURA'
    COD_6_CASTILLA_LEON = '6 - CASTILLA LEON'
    COD_7_CATALUNA = '7 - CATALUÑA'
    COD_8_GALICIA = '8 - GALICIA'
    COD_9_MADRID = '9 - MADRID'
    COD_10_PAIS_VASCO = '10 - PAIS VASCO'
    COD_11_VALENCIA_MURCIA_BALEARES = '11 - VALENCIA / MURCIA / BALEARES'
    COD_101_ANDALUCIA = '101 - ANDALUCIA'
    COD_102_ARAGON_NAVARRA_LA_RIOJA = '102 - ARAGON / NAVARRA / LA RIOJA'
    COD_103_CANARIAS = '103 - CANARIAS'
    COD_104_CANTABRIA_ASTURIAS = '104 - CANTABRIA / ASTURIAS'
    COD_105_CASTILLA_LA_MANCHA_EXTREMADURA = '105 - CASTILLA LA MANCHA / EXTREMADURA'
    COD_106_CASTILLA_LEON = '106 - CASTILLA LEON'
    COD_107_CATALUNA = '107 - CATALUÑA'
    COD_108_GALICIA = '108 - GALICIA'
    COD_109_MADRID = '109 - MADRID'
    COD_110_PAIS_VASCO = '110 - PAIS VASCO'
    COD_111_VALENCIA_MURCIA_BALEARES = '111 - VALENCIA / MURCIA / BALEARES'


class ZonaIaemi(str, Enum):
    """Zonas geográficas IAEMI."""

    COD_10801_PERIFERIA_1 = '10801 - Periferia 1'
    COD_10802_PERIFERIA_2 = '10802 - Periferia 2'
    COD_10803_PERIFERIA_3 = '10803 - Periferia 3'
    COD_10811_NEGOCIOS = '10811 - Negocios'
    COD_10812_NUEVAS_AREAS = '10812 - Nuevas áreas'
    COD_10813_RESTO = '10813 - Resto'
    COD_12801_NORTE_NACIONAL_I_CTRA_COLMENAR = '12801 - Norte NACIONAL I, ctra COLMENAR'
    COD_12802_ESTE_NACIONAL_II = '12802 - Este NACIONAL II'
    COD_12803_OESTE_NACIONAL_VI = '12803 - Oeste NACIONAL VI'
    COD_12804_SUR_NACIONALES_III_IV_Y_V = '12804 - Sur NACIONALES III, IV y V'
    COD_12811_NEGOCIOS = '12811 - Negocios'
    COD_12812_NORTE_DESDE_PLAZA_DE_CASTILLA = '12812 - Norte, desde PLAZA DE CASTILLA'
    COD_12813_ESTE_DESDE_M_30 = '12813 - Este, desde M-30'
    COD_12814_CENTRO = '12814 - Centro'
    COD_12815_SUR_DESDE_ATOCHA_EMBAJADORES = '12815 - Sur, desde ATOCHA, EMBAJADORES'
    COD_12816_OESTE_DESDE_M_30 = '12816 - Oeste, desde M-30'
    COD_0_SIN_ZONA = '0 - Sin Zona'


class TipoUsoPartes(str, Enum):
    """Usos principales permitidos para instrumento TIPOINSTRU=1 (PARTES) en tipuso.dbf."""

    R_RESIDENCIAL = 'R - Residencial'
    C_COMERCIAL = 'C - Comercial'
    T_TERCIARIO = 'T - Terciario'
    D_DOTACIONAL = 'D - Dotacional'
    I_INDUSTRIAL = 'I - Industrial'
    A_ANEXO = 'A - Anexo'


class TipoUsoEdificios(str, Enum):
    """Usos principales permitidos para instrumento TIPOINSTRU=2 (EDIFICIOS) en tipuso.dbf."""

    R_RESIDENCIAL = 'R - Residencial'
    C_COMERCIAL = 'C - Comercial'
    T_TERCIARIO = 'T - Terciario'
    D_DOTACIONAL = 'D - Dotacional'
    I_INDUSTRIAL = 'I - Industrial'
    A_ANEXO = 'A - Anexo'


class TipoUsoTerrenos(str, Enum):
    """Usos principales permitidos para instrumento TIPOINSTRU=3 (TERRENOS) en tipuso.dbf."""

    R_RESIDENCIAL = 'R - Residencial'
    C_COMERCIAL = 'C - Comercial'
    T_TERCIARIO = 'T - Terciario'
    D_DOTACIONAL = 'D - Dotacional'
    I_INDUSTRIAL = 'I - Industrial'
    A_ANEXO = 'A - Anexo'


class TipoUsoFincasRusticas(str, Enum):
    """Usos principales permitidos para instrumento TIPOINSTRU=4 (FINCAS RUSTICAS) en tipuso.dbf."""

    F_FINCA = 'F - Finca'
    E_REGADIOS = 'E - Regadios'
    N_SECANO = 'N - Secano'
    L_FORESTAL = 'L - Forestal'
    P_PASTOS = 'P - Pastos'
    K_PORCINO = 'K - Porcino'
    S_VACUNO = 'S - Vacuno'
    W_CABALLAR = 'W - Caballar'
    Z_AVICOLA = 'Z - Avicola'
    M_LABOR_SECANO = 'm - Labor secano'
    B_LABOR_REGADIO = 'b - Labor regadio'
    G_FRUTALES_DE_HUESO = 'g - Frutales de hueso'
    Y_FRUTALES_DE_PEPITA = 'Y - Frutales de pepita'
    Y_FRUTALES_DE_FRUTO_SECO = 'y - Frutales de fruto seco'
    J_VINEDO = 'j - Viñedo'
    K_OLIVAR = 'k - Olivar'
    O_HUERTA = 'o - Huerta'
    P_CULTIVO_BAJO_PLASTICO = 'p - Cultivo bajo plástico'
    Q_FORRAJEROS = 'q - Forrajeros'
    Q_IMPRODUCTIVOS = 'Q - Improductivos'
    S_CULTIVOS_INDUSTRIALES = 's - Cultivos industriales'
    U_CULTIVOS_INTENSIVOS = 'u - Cultivos intensivos'
    U_CULTIVOS_EXTENSIVOS = 'U - Cultivos extensivos'
    V_EXP_GANADERA_INTENSIVA = 'V - Exp. Ganadera intensiva'
    V_EXP_GANADERA_EXTENSIVA = 'v - Exp. Ganadera extensiva'
    W_VARIOS_APROVECHAMIENTOS = 'w - Varios aprovechamientos'
    A_USO_AGRICOLA = 'a - Uso agrícola'
    C_USO_GANADERO = 'c - Uso Ganadero'
    D_USO_AGROINDUSTRIAL = 'd - Uso agroindustrial'
    E_POR_SUPERFICIE = 'e - Por Superficie'
    F_PARTIDA_ALZADA = 'f - Partida Alzada'


class TipoUsoOtrasTasaciones(str, Enum):
    """Usos principales permitidos para instrumento TIPOINSTRU=5 (OTRAS TASACIONES) en tipuso.dbf."""

    M_MAQUINARIA = 'M - Maquinaria'
    B_NAVES_ACUATICAS = 'B - Naves acuáticas'
    V_AERONAVES = 'V - Aeronaves'
    G_NEGOCIOS = 'G - Negocios'
    Y_ACTIVOS_FINANCIEROS = 'Y - Activos Financieros'
    J_ARTES_Y_JOYAS = 'J - Artes y Joyas'
    H_SEMOVIVIENTES = 'H - Semovivientes'
    X_PROPIEDAD_INTELECTUAL = 'X - Propiedad intelectual'
    U_RECURSOS_NATURALES = 'U - Recursos naturales'
    O_OTROS = 'O - Otros'


class DatosAuxAcristala(str, Enum):
    """Sub-catálogo `ACRISTALA` extraído de DATOSAUX.DBF."""

    COD_01_LUNA_SIMPLE = '01 - Luna Simple'
    COD_02_CLIMALIT = '02 - Climalit'
    COD_03_SECURIT = '03 - Securit'
    COD_04_BLINDADO = '04 - Blindado'


class DatosAuxActividad(str, Enum):
    """Sub-catálogo `ACTIVIDAD` extraído de DATOSAUX.DBF."""

    COD_01_RESTAURANTE = '01 - Restaurante'
    COD_02_PANADERIA = '02 - Panadería'
    COD_03_PERFUMERIA = '03 - Perfumería'
    COD_04_TALLER_MECANICO = '04 - Taller Mecánico'


class DatosAuxAireacond(str, Enum):
    """Sub-catálogo `AIREACOND` extraído de DATOSAUX.DBF."""

    COD_01_NO_TIENE = '01 - No Tiene'
    COD_02_INDIVIDUAL = '02 - Individual'
    COD_03_CENTRAL = '03 - Central'


class DatosAuxAparcexter(str, Enum):
    """Sub-catálogo `APARCEXTER` extraído de DATOSAUX.DBF."""

    COD_01_PARKING = '01 - Parking'
    COD_02_SUPERFICIE = '02 - Superficie'


class DatosAuxAparcinter(str, Enum):
    """Sub-catálogo `APARCINTER` extraído de DATOSAUX.DBF."""

    COD_01_SOTANO = '01 - Sotano'
    COD_02_SUPERFICIE = '02 - Superficie'


class DatosAuxAseos(str, Enum):
    """Sub-catálogo `ASEOS` extraído de DATOSAUX.DBF."""

    COD_01_NO_TIENE = '01 - No Tiene'
    COD_02_INDIVIDUALES = '02 - Individuales'
    COD_03_COMUNITARIOS = '03 - Comunitarios'


class DatosAuxCaldera(str, Enum):
    """Sub-catálogo `CALDERA` extraído de DATOSAUX.DBF."""

    COD_01_CENTRAL = '01 - Central'
    COD_02_INDIVIDUAL = '02 - Individual'
    COD_03_NO_TIENE = '03 - No tiene'


class DatosAuxCalefaccio(str, Enum):
    """Sub-catálogo `CALEFACCIO` extraído de DATOSAUX.DBF."""

    COD_01_NO_TIENE = '01 - No Tiene'
    COD_02_INDIVIDUAL = '02 - Individual'
    COD_03_CENTRAL = '03 - Central'


class DatosAuxCarpexter(str, Enum):
    """Sub-catálogo `CARPEXTER` extraído de DATOSAUX.DBF."""

    COD_02_METALICA = '02 - Metálica'
    COD_03_MADERA = '03 - Madera'
    COD_04_HIERRO = '04 - Hierro'
    COD_04_ALUMINIO = '04 - Aluminio'
    COD_04_ALUMINIO_LACADO = '04 - Aluminio Lacado'
    COD_04_PVC = '04 - PVC'


class DatosAuxCarpinter(str, Enum):
    """Sub-catálogo `CARPINTER` extraído de DATOSAUX.DBF."""

    COD_02_METALICA = '02 - Metálica'
    COD_03_MADERA = '03 - Madera'


class DatosAuxCombustiaa(str, Enum):
    """Sub-catálogo `COMBUSTIAA` extraído de DATOSAUX.DBF."""

    COD_01_ELECTRICIDAD = '01 - Electricidad'
    COD_02_GAS = '02 - Gas'
    COD_03_GASOLEO = '03 - Gasoleo'


class DatosAuxCombustibl(str, Enum):
    """Sub-catálogo `COMBUSTIBL` extraído de DATOSAUX.DBF."""

    COD_01_GAS_NATURAL = '01 - Gas Natural'
    COD_02_GAS_PROPANO = '02 - Gas Propano'
    COD_03_GAS_BUTANO = '03 - Gas Butano'
    COD_04_GASOLEO = '04 - Gasoleo'
    COD_05_ELECTRICIDAD = '05 - Electricidad'
    COD_06_CARBON = '06 - Carbón'


class DatosAuxComunicaci(str, Enum):
    """Sub-catálogo `COMUNICACI` extraído de DATOSAUX.DBF."""

    COD_01_M_30 = '01 - M-30'
    COD_02_M_40 = '02 - M-40'
    COD_03_A_6 = '03 - A-6'
    COD_04_N_603 = '04 - N-603'
    COD_05_N_1 = '05 - N-1'
    COD_06_N_III = '06 - N-III'


class DatosAuxCubierta(str, Enum):
    """Sub-catálogo `CUBIERTA` extraído de DATOSAUX.DBF."""

    COD_01_ALIMINIO = '01 - Aliminio'
    COD_02_PIZARRA = '02 - Pizarra'
    COD_03_TEJA = '03 - Teja'
    COD_04_TERRAZO = '04 - Terrazo'
    COD_05_URALITA = '05 - Uralita'


class DatosAuxDatostelef(str, Enum):
    """Sub-catálogo `DATOSTELEF` extraído de DATOSAUX.DBF."""

    COD_01_TELEFONO = '01 - Teléfono'


class DatosAuxDestinoact(str, Enum):
    """Sub-catálogo `DESTINOACT` extraído de DATOSAUX.DBF."""

    COD_01_UNO = '01 - UNO'
    COD_02_DOS = '02 - DOS'
    COD_03_TRES = '03 - TRES'


class DatosAuxDisposicio(str, Enum):
    """Sub-catálogo `DISPOSICIO` extraído de DATOSAUX.DBF."""

    COD_01_EN_LINEA = '01 - En línea'
    COD_02_EN_BATERIA = '02 - En batería'


class DatosAuxDistancias(str, Enum):
    """Sub-catálogo `DISTANCIAS` extraído de DATOSAUX.DBF."""

    COD_01_0_50_METROS = '01 - 0-50 Metros.'
    COD_02_50_100_METROS = '02 - 50-100 Metros.'
    COD_03_100_200_METROS = '03 - 100-200 Metros'
    COD_04_MAS_DE_200_METROS = '04 - Más de 200 Metros.'
    COD_05_NI_SE_SABE = '05 - Ni se sabe.'


class DatosAuxEmisoraa(str, Enum):
    """Sub-catálogo `EMISORAA` extraído de DATOSAUX.DBF."""

    COD_01_FAN_COIL = '01 - Fan-Coil'
    COD_02_CONDUCTORES_CHAPA = '02 - Conductores chapa'
    COD_03_CONDUCTORES_FIBRA = '03 - Conductores fibra'
    COD_04_CONSOLAS = '04 - Consolas'


class DatosAuxEmisorcal(str, Enum):
    """Sub-catálogo `EMISORCAL` extraído de DATOSAUX.DBF."""

    COD_01_CHAPA_DE_ACERO = '01 - Chapa de Acero'
    COD_02_ALUMINIO_EXTRUIDO = '02 - Aluminio Extruído'
    COD_03_HIERRO_FUNDIDO = '03 - Hierro fundido'


class DatosAuxEmplazamie(str, Enum):
    """Sub-catálogo `EMPLAZAMIE` extraído de DATOSAUX.DBF."""

    PK = 'PK - PK.'
    NR_NO = 'NR - Nº'
    BL_BLOQUE = 'BL - Bloque'
    PO_PORTAL = 'PO - Portal'
    ES_ESCALERA = 'ES - Escalera'
    PL_PLANTA = 'PL - Planta'
    PI_PISO = 'PI - Piso'
    PT_PUERTA = 'PT - Puerta'
    PA_PARCELA = 'PA - Parcela'
    NA_NAVE = 'NA - Nave'
    OF_OFICINA = 'OF - Oficina'
    VI_VIVIENDA = 'VI - Vivienda'
    LO_LOCAL = 'LO - Local'


class DatosAuxEntidadfin(str, Enum):
    """Sub-catálogo `ENTIDADFIN` extraído de DATOSAUX.DBF."""

    COD_01_BBV = '01 - BBV'
    COD_02_CAJA_MADRID = '02 - Caja Madrid'
    COD_03_BSCH = '03 - BSCH'


class DatosAuxEquipamien(str, Enum):
    """Sub-catálogo `EQUIPAMIEN` extraído de DATOSAUX.DBF."""

    COD_01_COLEGIOS = '01 - Colegios'
    COD_02_PARQUE = '02 - Parque'
    COD_03_ZONAS_COMERCIALES = '03 - Zonas Comerciales'
    COD_04_ZONAS_DEPORTIVAS = '04 - Zonas Deportivas'
    COD_05_CENTRO_SALUD = '05 - Centro Salud'


class DatosAuxEstadocon(str, Enum):
    """Sub-catálogo `ESTADOCON` extraído de DATOSAUX.DBF."""

    COD_01_BUENO = '01 - Bueno'
    COD_02_MALO = '02 - Malo'
    COD_03_REGULAR = '03 - Regular'
    COD_04_REFORMADO = '04 - Reformado'
    COD_05_NECESITA_REFORMA = '05 - Necesita Reforma'


class DatosAuxEstadoedi(str, Enum):
    """Sub-catálogo `ESTADOEDI` extraído de DATOSAUX.DBF."""

    COD_01_BUENO = '01 - Bueno'
    COD_02_MALO = '02 - Malo'
    COD_03_REGULAR = '03 - Regular'
    COD_04_REHABILITADO = '04 - Rehabilitado'


class DatosAuxEstadotrga(str, Enum):
    """Sub-catálogo `ESTADOTRGA` extraído de DATOSAUX.DBF."""

    COD_01_MAL = '01 - MAL'
    COD_02_BIEN = '02 - BIEN'
    COD_03_REGULAR = '03 - REGULAR'


class DatosAuxEstadoviv(str, Enum):
    """Sub-catálogo `ESTADOVIV` extraído de DATOSAUX.DBF."""

    COD_01_VACIA = '01 - Vacía'
    COD_02_AMUEBLADA = '02 - Amueblada'
    COD_03_PDTE_1A_OCUPACION = '03 - Pdte. 1ª Ocupación'
    COD_04_HABITADA_PROPIEDAD = '04 - Habitada Propiedad'
    COD_05_NECESITA_REFORMA = '05 - Necesita Reforma'


class DatosAuxEstancias(str, Enum):
    """Sub-catálogo `ESTANCIAS` extraído de DATOSAUX.DBF."""

    COD_01_SALON = '01 - Salón'
    COD_02_COMEDOR = '02 - Comedor'
    COD_03_DORMITORIOS = '03 - Dormitorios'
    COD_04_COCINA = '04 - Cocina'
    COD_05_BANOS = '05 - Baños'
    COD_06_ASEO = '06 - Aseo'
    COD_07_PL_BAJA = '07 - Pl. Baja'
    COD_08_PL_ALTA = '08 - Pl. Alta'
    COD_09_PL_SEMISOTANO = '09 - Pl. Semisótano'
    COD_10_PL_SOTANO = '10 - Pl. Sótano'
    COD_11_PL_ATICO = '11 - Pl. Ático'


class DatosAuxEstructura(str, Enum):
    """Sub-catálogo `ESTRUCTURA` extraído de DATOSAUX.DBF."""

    COD_01_HORMIGON_ARMADO = '01 - Hormigón Armado'
    COD_02_MADERA = '02 - Madera'
    COD_03_METALICA = '03 - Metálica'
    COD_04_MIXTA = '04 - Mixta'
    COD_05_MUROS_DE_CARGA = '05 - Muros de Carga'


class DatosAuxFachadprin(str, Enum):
    """Sub-catálogo `FACHADPRIN` extraído de DATOSAUX.DBF."""

    COD_01_LADRILLO_VISTO = '01 - Ladrillo Visto'
    COD_02_MONOCAPA = '02 - Monocapa'
    COD_03_ENFOSCADO = '03 - Enfoscado'
    COD_04_PIEDRA = '04 - Piedra'
    COD_05_TIROLESA = '05 - Tirolesa'
    COD_06_MADERA = '06 - Madera'
    COD_07_METALICA = '07 - Metálica'
    COD_08_PLASTICO = '08 - Plástico'


class DatosAuxGasnatural(str, Enum):
    """Sub-catálogo `GASNATURAL` extraído de DATOSAUX.DBF."""

    COD_01_GAS_CIUDAD = '01 - Gas Ciudad'
    COD_02_PROPANO = '02 - Propano'


class DatosAuxInmobiliar(str, Enum):
    """Sub-catálogo `INMOBILIAR` extraído de DATOSAUX.DBF."""

    COD_01_CISMISA = '01 - CISMISA'


class DatosAuxInstalext(str, Enum):
    """Sub-catálogo `INSTALEXT` extraído de DATOSAUX.DBF."""

    COD_01_PISCINA = '01 - Piscina'
    COD_02_PISTA_DE_TENIS = '02 - Pista de Tenis'
    COD_03_PADDLE = '03 - Paddle'
    COD_04_GIMNASIO = '04 - Gimnasio'
    COD_05_SAUNA = '05 - Sauna'


class DatosAuxKwcontrata(str, Enum):
    """Sub-catálogo `KWCONTRATA` extraído de DATOSAUX.DBF."""

    COD_01_3_3_KW = '01 - 3,3 KW'
    COD_02_4_4_KW = '02 - 4,4 KW'
    COD_03_5_5_KW = '03 - 5,5 KW'
    COD_04_6_6_KW = '04 - 6,6 KW'


class DatosAuxPavimentos(str, Enum):
    """Sub-catálogo `PAVIMENTOS` extraído de DATOSAUX.DBF."""

    COD_01_GRES = '01 - Gres'
    COD_02_MARMOL = '02 - Mármol'
    COD_03_TARIMA = '03 - Tarima'
    COD_04_TERRAZO = '04 - Terrazo'
    COD_05_BALDOSA = '05 - Baldosa'
    COD_06_LOSETA = '06 - Loseta'
    COD_07_PLAQUETA = '07 - Plaqueta'
    COD_08_CERAMICA = '08 - Ceramica'


class DatosAuxPlanta(str, Enum):
    """Sub-catálogo `PLANTA` extraído de DATOSAUX.DBF."""

    COD_01_1A = '01 - 1ª'
    COD_02_2A = '02 - 2ª'
    COD_03_3A = '03 - 3ª'


class DatosAuxPosicion(str, Enum):
    """Sub-catálogo `POSICION` extraído de DATOSAUX.DBF."""

    COD_01_ESQUINA = '01 - Esquina'
    COD_02_INTERIOR = '02 - Interior'
    COD_03_FRONTAL = '03 - Frontal'
    COD_04_TRASERO = '04 - Trasero'


class DatosAuxPuertaent(str, Enum):
    """Sub-catálogo `PUERTAENT` extraído de DATOSAUX.DBF."""

    COD_01_MADERA = '01 - Madera'
    COD_02_METALICA = '02 - Metálica'
    COD_03_BLINDADA = '03 - Blindada'


class DatosAuxSeguredi(str, Enum):
    """Sub-catálogo `SEGUREDI` extraído de DATOSAUX.DBF."""

    COD_01_CIRCUITO_CERRADO = '01 - Circuito Cerrado'
    COD_02_GUARDIA_JURADO = '02 - Guardia Jurado'


class DatosAuxSegurinter(str, Enum):
    """Sub-catálogo `SEGURINTER` extraído de DATOSAUX.DBF."""

    COD_02_ALARMA = '02 - Alarma'
    COD_03_CIRCUITO_CERRADO = '03 - Circuito Cerrado'


class DatosAuxSitiosinte(str, Enum):
    """Sub-catálogo `SITIOSINTE` extraído de DATOSAUX.DBF."""

    COD_01_MUSEO_DEL_PRADO = '01 - Museo del Prado'
    COD_02_HIPERCOR = '02 - Hipercor'
    COD_03_GASOLINERA = '03 - Gasolinera'
    COD_04_RETIRO = '04 - Retiro'
    COD_05_CASA_DE_CAMPO = '05 - Casa de Campo'


class DatosAuxSoctasacio(str, Enum):
    """Sub-catálogo `SOCTASACIO` extraído de DATOSAUX.DBF."""

    COD_01_TASAMADRID = '01 - Tasamadrid'
    COD_02_TINSA = '02 - Tinsa'
    COD_03_UNITASA = '03 - UniTasa'
    COD_04_ENTASA = '04 - Entasa'


class DatosAuxTelefono(str, Enum):
    """Sub-catálogo `TELEFONO` extraído de DATOSAUX.DBF."""

    COD_02_PUBLICO = '02 - Público'
    COD_03_PRIVADO = '03 - Privado'


class DatosAuxTipinstala(str, Enum):
    """Sub-catálogo `TIPINSTALA` extraído de DATOSAUX.DBF."""

    COD_01_AGUA_CALIENTE = '01 - Agua Caliente'
    COD_02_CALEFACCION = '02 - Calefacción'
    COD_03_AIRE_ACONDICIONADO = '03 - Aire Acondicionado'


class DatosAuxTipmanzana(str, Enum):
    """Sub-catálogo `TIPMANZANA` extraído de DATOSAUX.DBF."""

    COD_01_ABIERTA = '01 - Abierta'
    COD_02_CERRADA = '02 - Cerrada'


class DatosAuxTipoaltura(str, Enum):
    """Sub-catálogo `TIPOALTURA` extraído de DATOSAUX.DBF."""

    COD_01_PISO_2O_AL_PENULTIMO = '01 - Piso(2º al penúltimo)'
    COD_02_SOTANO = '02 - Sótano'
    COD_03_SEMISOTANO = '03 - Semisótano'
    COD_04_BAJO = '04 - Bajo'
    COD_05_PRIMERO = '05 - Primero'
    COD_06_ENTREPLANTA = '06 - Entreplanta'
    COD_07_PRINCIPAL = '07 - Principal'
    COD_08_ULTIMO = '08 - Último'


class DatosAuxTipoedifi(str, Enum):
    """Sub-catálogo `TIPOEDIFI` extraído de DATOSAUX.DBF."""

    COD_01_VIVIENDA = '01 - Vivienda'
    COD_02_LOCAL_COMERCIAL = '02 - Local Comercial'
    COD_03_EDIFICIO_INDEPENDIENTE = '03 - Edificio Independiente'
    COD_04_EDIFICIO_DE_OFICINAS = '04 - Edificio de Oficinas'


class DatosAuxTipoficina(str, Enum):
    """Sub-catálogo `TIPOFICINA` extraído de DATOSAUX.DBF."""

    COD_01_TIPO_1 = '01 - Tipo 1'
    COD_02_TIPO_2 = '02 - Tipo 2'
    COD_03_TIPO_3 = '03 - Tipo 3'


class DatosAuxTipoplaza(str, Enum):
    """Sub-catálogo `TIPOPLAZA` extraído de DATOSAUX.DBF."""

    COD_01_SIMPLE = '01 - Simple'
    COD_02_DOBLE = '02 - Doble'


class DatosAuxTipportal(str, Enum):
    """Sub-catálogo `TIPPORTAL` extraído de DATOSAUX.DBF."""

    COD_01_GRES = '01 - Gres'
    COD_02_MADERA = '02 - Madera'
    COD_03_MARMOL = '03 - Marmol'
    COD_04_TERRAZO = '04 - Terrazo'


class DatosAuxTipportero(str, Enum):
    """Sub-catálogo `TIPPORTERO` extraído de DATOSAUX.DBF."""

    COD_01_NO_TIENE = '01 - No Tiene'
    COD_02_FISICO = '02 - Físico'
    COD_03_AUTOMATICO = '03 - Automático'
    COD_04_AMBOS = '04 - Ambos'


class DatosAuxTransporte(str, Enum):
    """Sub-catálogo `TRANSPORTE` extraído de DATOSAUX.DBF."""

    COD_01_AUTOBUSES = '01 - Autobuses.'
    COD_02_METRO = '02 - Metro'
    COD_03_FF_CC = '03 - FF.CC.'
    COD_04_AEROPUERTO = '04 - Aeropuerto'
    COD_05_PUERTO = '05 - Puerto'
    COD_06_HOSPITAL = '06 - Hospital'
    COD_07_ESTADIO = '07 - Estadio'


class DatosAuxUsos(str, Enum):
    """Sub-catálogo `USOS` extraído de DATOSAUX.DBF."""

    COD_01_RESIDENCIAL = '01 - Residencial'
    COD_02_TERCIARIO = '02 - Terciario'
    COD_03_INDUSTRIAL = '03 - Industrial'
    COD_04_DOTACIONAL = '04 - Dotacional'
    COD_05_COMERCIAL = '05 - Comercial'


class DatosAuxVentilacio(str, Enum):
    """Sub-catálogo `VENTILACIO` extraído de DATOSAUX.DBF."""

    COD_01_FORZADA = '01 - Forzada'
    COD_02_NATURAL = '02 - Natural'


class AuxTriaNivelYEntorno(str, Enum):
    """Criterio TRIA tipo 1: nivel socio-económico de zona, superficie parcela/local, cercanía vías rápidas o tipo edificio/zona según uso."""

    COD_1_ALTO_NIVEL_SOCIO_ECONOMICO_ZONA = '1 - Alto (Nivel socio-económico Zona)'
    COD_2_MEDIO_ALTO_NIVEL_SOCIO_ECONOMICO_ZONA = '2 - Medio Alto (Nivel socio-económico Zona)'
    COD_3_MEDIO_NIVEL_SOCIO_ECONOMICO_ZONA = '3 - Medio (Nivel socio-económico Zona)'
    COD_4_MEDIO_BAJO_NIVEL_SOCIO_ECONOMICO_ZONA = '4 - Medio Bajo (Nivel socio-económico Zona)'
    COD_5_BAJO_NIVEL_SOCIO_ECONOMICO_ZONA = '5 - Bajo (Nivel socio-económico Zona)'
    COD_1_3_000_SUPERFICIE_PARCELA_M2 = '1 - > 3.000 (Superficie Parcela (m2))'
    COD_2_1_601_3_000_SUPERFICIE_PARCELA = '2 - 1.601-3.000 (Superficie Parcela (m2))'
    COD_3_601_1_600_SUPERFICIE_PARCELA_M2 = '3 - 601-1.600 (Superficie Parcela (m2))'
    COD_4_250_600_SUPERFICIE_PARCELA_M2 = '4 - 250-600 (Superficie Parcela (m2))'
    COD_5_250_SUPERFICIE_PARCELA_M2 = '5 - < 250 (Superficie Parcela (m2))'
    COD_1_65_SUPERFICIE_LOCAL_M2 = '1 - <= 65 (Superficie Local (m2))'
    COD_2_66_100_SUPERFICIE_LOCAL_M2 = '2 - 66-100 (Superficie Local (m2))'
    COD_3_101_150_SUPERFICIE_LOCAL_M2 = '3 - 101-150 (Superficie Local (m2))'
    COD_4_151_200_SUPERFICIE_LOCAL_M2 = '4 - 151-200 (Superficie Local (m2))'
    COD_5_200_SUPERFICIE_LOCAL_M2 = '5 - > 200 (Superficie Local (m2))'
    COD_1_INMEDIATO_CERCANIA_VIAS_RAPIDAS = '1 - Inmediato (Cercanía vías rápidas)'
    COD_2_PROXIMO_CERCANIA_VIAS_RAPIDAS = '2 - Próximo (Cercanía vías rápidas)'
    COD_3_LEJANO_CERCANIA_VIAS_RAPIDAS = '3 - Lejano (Cercanía vías rápidas)'
    COD_1_EE_EN_CN_TIPO_EDIFICIO_Y = '1 - EE en CN (Tipo Edificio y Tipo Zona)'
    COD_2_EM_EN_CN_TIPO_EDIFICIO_Y = '2 - EM en CN (Tipo Edificio y Tipo Zona)'
    COD_3_EE_CERCA_CN_TIPO_EDIFICIO_Y = '3 - EE cerca CN (Tipo Edificio y Tipo Zona)'
    COD_4_EM_CERCA_CN_TIPO_EDIFICIO_Y = '4 - EM cerca CN (Tipo Edificio y Tipo Zona)'
    COD_5_LEJOS_CN_TIPO_EDIFICIO_Y_TIPO = '5 - Lejos CN (Tipo Edificio y Tipo Zona)'


class AuxTriaSituacionYTipo(str, Enum):
    """Criterio TRIA tipo 2: situación dentro de zona, tipología unifamiliar (aislada/pareada/adosada) o interés comercial."""

    COD_1_BUENA_SITUACION_DENTRO_DE_ZONA = '1 - Buena (Situación dentro de zona)'
    COD_2_NEUTRA_SITUACION_DENTRO_DE_ZONA = '2 - Neutra (Situación dentro de zona)'
    COD_3_MALA_SITUACION_DENTRO_DE_ZONA = '3 - Mala (Situación dentro de zona)'
    COD_1_AISLADA_TIPO = '1 - Aislada (Tipo)'
    COD_2_PAREADA_TIPO = '2 - Pareada (Tipo)'
    COD_3_ADOSADA_TIPO = '3 - Adosada (Tipo)'
    COD_1_BUENO_INTERES_COMERCIAL_ZONA = '1 - Bueno (Interés Comercial Zona)'
    COD_2_NEUTRO_INTERES_COMERCIAL_ZONA = '2 - Neutro (Interés Comercial Zona)'
    COD_3_MALO_INTERES_COMERCIAL_ZONA = '3 - Malo (Interés Comercial Zona)'


class AuxTriaCalidadYFachada(str, Enum):
    """Criterio TRIA tipo 3: calidad de construcción (Alta/Media/Baja) o longitud de fachada en locales."""

    COD_1_ALTA_CALIDAD_CONSTRUCCION = '1 - Alta (Calidad Construcción)'
    COD_2_MEDIA_CALIDAD_CONSTRUCCION = '2 - Media (Calidad Construcción)'
    COD_3_BAJA_CALIDAD_CONSTRUCCION = '3 - Baja (Calidad Construcción)'
    COD_1_10_LONGITUD_FACHADA_M = '1 - > 10 (Longitud fachada (m))'
    COD_2_3_10_LONGITUD_FACHADA_M = '2 - 3-10 (Longitud fachada (m))'
    COD_3_3_LONGITUD_FACHADA_M = '3 - < 3 (Longitud fachada (m))'


class TipoInmuebleBE2014(str, Enum):
    """Tipología de inmueble según clasificación del Banco de España (2014). (RESLARGA.DBF, CLAVE='TIPOBE2014')."""

    COD_110_TERRENOS_DISTINTOS_DEL_NIVEL_URBANISTICO = '110 - Terrenos distintos del nivel urbanístico I'
    COD_111_TERRENOS_DE_NIVEL_URBANISTICO_I = '111 - Terrenos de nivel urbanístico I'
    COD_112_FINCAS_RUSTICAS = '112 - Fincas rústicas'
    COD_120_EDIFICIOS_EN_PROYECTO_OBRA_NUEVA = '120 - Edificios en Proyecto Obra Nueva'
    COD_121_EDIFICIOS_EN_PROYECTO_DE_REHABILITACION = '121 - Edificios en Proyecto de rehabilitación'
    COD_131_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '131 - Edificios y elementos en construcción o rehabilitación de uso residencial 1ª residencia'
    COD_132_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '132 - Edificios y elementos en construcción o rehabilitación de uso residencial 2ª residencia'
    COD_133_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '133 - Edificios y elementos en construcción o rehabilitación de oficinas'
    COD_134_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '134 - Edificios y elementos en construcción o rehabilitación de uso comercial'
    COD_135_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '135 - Edificios y elementos en construcción o rehabilitación Industriales'
    COD_136_EDIFICIOS_Y_ELEMENTOS_EN_CONSTRUCCION_O = '136 - Edificios y elementos en construcción o rehabilitación Otros Edificios'
    COD_141_EDIFICIOS_TERMINADOS_DE_USO_RESIDENCIAL = '141 - Edificios terminados de uso residencial de 1ª residencia'
    COD_142_EDIFICIOS_TERMINADOS_DE_USO_RESIDENCIAL = '142 - Edificios terminados de uso residencial de 2ª residencia'
    COD_143_EDIFICIOS_TERMINADOS_DE_OFICINAS = '143 - Edificios terminados de oficinas'
    COD_144_EDIFICIOS_TERMINADOS_DE_USO_COMERCIAL = '144 - Edificios terminados de uso comercial'
    COD_145_EDIFICIOS_TERMINADOS_DE_INDUSTRIALES = '145 - Edificios terminados de Industriales'
    COD_146_EDIFICIOS_TERMINADOS_OTROS_EDIFICIOS = '146 - Edificios terminados Otros Edificios'
    COD_151_ELEMENTOS_TERMINADO_VIVIENDAS_SITUADAS_E = '151 - Elementos Terminado Viviendas situadas en edificios o bloques'
    COD_152_ELEMENTOS_TERMINADO_VIVIENDAS_UNIFAMILIA = '152 - Elementos Terminado Viviendas unifamiliares'
    COD_153_ELEMENTOS_TERMINADO_OFICINAS_ELEMENTOS_D = '153 - Elementos Terminado Oficinas (Elementos de edificios)'
    COD_154_ELEMENTOS_TERMINADO_LOCALES_COMERCIALES = '154 - Elementos Terminado Locales comerciales (Elementos de edificios)'
    COD_155_ELEMENTOS_TERMINADO_OTROS_ELEMENTOS_DE_E = '155 - Elementos Terminado Otros elementos de edificios'
    COD_161_INMUEBLES_LIGADOS_A_UNA_EXPLOTACION_ECON = '161 - Inmuebles ligados a una explotación económica en construcción o rehabilitación'
    COD_162_INMUEBLES_LIGADOS_A_UNA_EXPLOTACION_ECON = '162 - Inmuebles ligados a una explotación económica terminados'
    COD_17_OTRAS_EDIFICACIONES = '17 - Otras Edificaciones'
    COD_21_MAQUINARIA_INSTALACIONES_Y_OTROS_BIENES = '21 - Maquinaria, instalaciones y otros bienes muebles corporales'
    COD_22_EMPRESAS = '22 - Empresas'
    COD_23_FONDOS_DE_COMERCIO_ACTIVOS_INMATERIALES = '23 - Fondos de comercio, activos inmateriales, opciones, derechos y otros'
    PRO1_PATRIMONIOS = 'PRO1 - Patrimonios'


class SituacionPlaneamiento(str, Enum):
    """Afección al planeamiento urbanístico vigente. (RESLARGA.DBF, CLAVE='SIUAFEPLAN')."""

    PLNAD_PLAN_GENERAL_APROBADO_DEFINITIVAMENTE = 'PLNAD - Plan general. Aprobado definitivamente'
    PLNNA_PLAN_GENERAL_NINGUNA_APROBACION = 'PLNNA - Plan general. Ninguna aprobación'
    PLNAI_PLAN_GENERAL_APROBADO_INICIALMENTE = 'PLNAI - Plan general. Aprobado inicialmente'
    PLNAP_PLAN_GENERAL_APROBADO_PROVISIONALMENTE = 'PLNAP - Plan general. Aprobado provisionalmente'
    NORAD_NORMAS_SUBSIDIARIAS_APROBADO_DEFINITIVAM = 'NORAD - Normas Subsidiarias. Aprobado definitivamente'
    NORNA_NORMAS_SUBSIDIARIAS_NINGUNA_APROBACION = 'NORNA - Normas Subsidiarias. Ninguna aprobación'
    NORAI_NORMAS_SUBSIDIARIAS_APROBADO_INICIALMENT = 'NORAI - Normas Subsidiarias. Aprobado inicialmente'
    NORAP_NORMAS_SUBSIDIARIAS_APROBADO_PROVISIONAL = 'NORAP - Normas Subsidiarias. Aprobado provisionalmente'
    DELAD_DELIMITACION_DEL_CASCO_URBANO_APROBADO_D = 'DELAD - Delimitación del casco urbano. Aprobado definitivamente'
    DELNA_DELIMITACION_DEL_CASCO_URBANO_NINGUNA_AP = 'DELNA - Delimitación del casco urbano. Ninguna aprobación'
    DELAI_DELIMITACION_DEL_CASCO_URBANO_APROBADO_I = 'DELAI - Delimitación del casco urbano. Aprobado inicialmente'
    DELAP_DELIMITACION_DEL_CASCO_URBANO_APROBADO_P = 'DELAP - Delimitación del casco urbano. Aprobado provisionalmente'
    OTRAD_OTRO_APROBADO_DEFINITIVAMENTE = 'OTRAD - Otro. Aprobado definitivamente'
    OTRNA_OTRO_NINGUNA_APROBACION = 'OTRNA - Otro. Ninguna aprobación'
    OTRAI_OTRO_APROBADO_INICIALMENTE = 'OTRAI - Otro. Aprobado inicialmente'
    OTRAP_OTRO_APROBADO_PROVISIONALMENTE = 'OTRAP - Otro. Aprobado provisionalmente'


class FinalidadBE(str, Enum):
    """Finalidad de la tasación según códigos del Banco de España. (RESLARGA.DBF, CLAVE='FINALIDEBE')."""

    COD_1_1_CONSTITUIR_GARANTIA_HIPOTECARIA_DE_PREST = '1.1 - Constituir garantía hipotecaria de préstamos sujetos a la Ley 2/1981'
    COD_1_2_CONSTITUIR_GARANTIA_HIPOTECARIA_DE_LOS_R = '1.2 - Constituir garantía hipotecaria de los restantes préstamos'
    COD_2_REQUERIDOS_POR_LAS_NORMAS_CONTABLES_QUE = '2 - Requeridos por las normas contables que rigen las entidades de crédito'
    COD_3_INMOVILIZADO_DE_COBERTURA_DE_LAS_PROVISI = '3 - Inmovilizado de cobertura de las provisiones técnicas de las entidades aseguradoras'
    COD_4_PATRIMONIO_DE_INSTITUCIONES_DE_INVERSION = '4 - Patrimonio de instituciones de inversión colectiva inmobiliarias'
    COD_5_PATRIMONIO_DE_FONDOS_DE_PENSIONES = '5 - Patrimonio de fondos de pensiones'
    COD_6_OTRAS_VALORACIONES_A_EFECTOS_MERCANTILES = '6 - Otras valoraciones a efectos mercantiles o contables'
    COD_7_ADQUISICION_O_VENTA = '7 - Adquisición o venta'
    COD_8_EXPROPIACIONES = '8 - Expropiaciones'
    COD_9_OTRAS_FINALIDADES = '9 - Otras finalidades'
    COD_2_2_CIRCULAR_4_2017_ANALISIS_Y_COBERTURA = '2.2 - Circular 4/2017. Análisis y cobertura riesgo de crédito'
    COD_2_3_CIRCULAR_4_2017_VALOR_DE_MERCADO = '2.3 - Circular 4/2017. Valor de Mercado para Adjudicados'


class DocumentacionRegistral(str, Enum):
    """Disponibilidad y suficiencia de la documentación registral. (RESLARGA.DBF, CLAVE='DREGISTRAL')."""

    SISUF_SI_SUFICIENTE = 'SISUF - SI. Suficiente.'
    SIINS_SI_INSUFICIENTE = 'SIINS - SI. Insuficiente.'
    SIPRE_SI_PRESCRITA = 'SIPRE - SI. Prescrita'
    SIEXP_SI_PERO_SIN_D_O_N = 'SIEXP - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. > de 4 años sin expediente sancionador'
    SILEG_SI_PERO_SIN_D_O_N = 'SILEG - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. < de 4 años y legalizable'
    SINOL_SI_PERO_SIN_D_O_N = 'SINOL - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. < de 4 años y no legalizable'
    SINOT_SI_PERO_SIN_D_O_N = 'SINOT - SI. Pero sin D.O.N. o ésta no está inscrita. No Terminada'
    SIPET_SI_PENDIENTE_INSCRIPCION_TODO_EL_INMUEBL = 'SIPET - SI. Pendiente inscripción. Todo el inmueble'
    SIPES_SI_PENDIENTE_INSCRIPCION_SEGREGACION = 'SIPES - SI. Pendiente inscripción. Segregación'
    SIPEA_SI_PENDIENTE_INSCRIPCION_SEGREGACION_Y_A = 'SIPEA - SI. Pendiente inscripción. Segregación y agrupación'
    NOSED_NO_SE_DISPONE = 'NOSED - No se dispone'


class TipoSueloUrbanistico(str, Enum):
    """Clasificación básica del suelo (Urbano, Urbanizable, No urbanizable). (RESLARGA.DBF, CLAVE='SIUTIPOSUE')."""

    URBAN_URBANO = 'URBAN - Urbano'
    URBLE_URBANIZABLE = 'URBLE - Urbanizable'
    NOURB_NO_URBANIZABLE = 'NOURB - No urbanizable'


class ClasificacionSueloDetalle(str, Enum):
    """Clasificación urbanística detallada del suelo (consolidado, delimitado, etc.). (RESLARGA.DBF, CLAVE='SIUCOMPR75')."""

    URBAC_SUELO_URBANO_CONSOLIDADO = 'URBAC - Suelo Urbano Consolidado'
    URBNC_SUELO_URBANO_NO_CONSOLIDADO = 'URBNC - Suelo Urbano No Consolidado'
    URDEL_SUELO_URBANIZABLE_DELIMITADO = 'URDEL - Suelo Urbanizable Delimitado'
    URNDE_SUELO_URBANIZABLE_NO_DELIMITADO = 'URNDE - Suelo Urbanizable No Delimitado'
    UZABL_SUELO_NO_URBANIZABLE = 'UZABL - Suelo No Urbanizable'
    OTROS_VER_OBSERVACIONES = 'OTROS - Ver observaciones'


class ComprobacionAfeccionUrbanistica(str, Enum):
    """Comprobación de sujeción a afección urbanística. (RESLARGA.DBF, CLAVE='SIUCOMPRO')."""

    SIUSI_SI_NO_SUJETO_A_AFECCION_URBANISTICA = 'SIUSI - SI. No sujeto a afección urbanística'
    SIUSA_SI_SUJETO_A_AFECCION_URBANISTICA = 'SIUSA - SI. Sujeto a afección urbanística'
    SIUNO_NO = 'SIUNO - NO'


class EstadoUrbanizacion(str, Enum):
    """Grado de ejecución de la urbanización del ámbito. (RESLARGA.DBF, CLAVE='SIUESTAURB')."""

    EURSI_SI_COMPLETAMENTE = 'EURSI - Si, completamente'
    EURNO_NO_SIN_URBANIZAR = 'EURNO - No, sin urbanizar'
    EURNC_NO_COMPLETAMENTE_PERO_ZONA_CONSOLIDADA = 'EURNC - No completamente pero zona consolidada.'
    EUREJ_EN_FASE_DE_URBANIZACION_O_EJECUTANDOSE = 'EUREJ - En fase de urbanización o ejecutándose o en proyecto.'


class EstadoGestionUrbanistica(str, Enum):
    """Situación de la gestión urbanística del terreno. (RESLARGA.DBF, CLAVE='SIUGESTION')."""

    SIUTG_TOTALMENTE_GESTIONADO = 'SIUTG - Totalmente gestionado.'
    SIUSC_PENDIENTE_DE_GESTION_A_DESARROLLAR_MEDIA = 'SIUSC - Pendiente de gestión a desarrollar mediante el sistema de Compensación'
    SIUCS_PENDIENTE_DE_GESTION_A_DESARROLLAR_MEDIA = 'SIUCS - Pendiente de gestión a desarrollar mediante el sistema de Cooperacion'
    SIUSE_PENDIENTE_DE_GESTION_A_DESARROLLAR_MEDIA = 'SIUSE - Pendiente de gestión a desarrollar mediante el sistema de Expropiación'
    SIUSO_PENDIENTE_DE_GESTION_A_DESARROLLAR_MEDIA = 'SIUSO - Pendiente de gestión a desarrollar mediante el sistema de Otros'


class TipoGestionUrbanistica(str, Enum):
    """Agente de gestión urbanística (privada, pública, mixta). (RESLARGA.DBF, CLAVE='SIUQUIGEST')."""

    PRIVA_GESTION_PRIVADA = 'PRIVA - Gestión privada'
    PUBLI_GESTION_PUBLICA = 'PUBLI - Gestión pública'
    MIXTA_GESTION_MIXTA_PRIVADA_Y_PUBLICA = 'MIXTA - Gestión mixta privada y pública'
    OTROS = 'OTROS - Otros'


class AdecuacionOrdenacionUrbanistica(str, Enum):
    """Adecuación del inmueble a la ordenación urbanística vigente. (RESLARGA.DBF, CLAVE='SIUPARORDE')."""

    PARSO_SI = 'PARSO - SI'
    PARNO_NO_EXCESO_SUPERFICIE_CONTROLAR_IDENTIFIC = 'PARNO - NO. Exceso superficie (Controlar Identificación Físico-Registral)'
    PARNF_NO_FUERA_DE_ORDENACION = 'PARNF - NO. Fuera de ordenación'
    PAFEX_SUJETO_A_EXPROPIACION = 'PAFEX - Sujeto a expropiación'
    PARNC_DATO_NO_CONSTATADO = 'PARNC - Dato no constatado'
    PAROT_OTRA_CASUISTICA = 'PAROT - Otra casuística'


class AdecuacionUsosUrbanisticos(str, Enum):
    """Adecuación del uso actual a los usos permitidos por el planeamiento. (RESLARGA.DBF, CLAVE='SIUPARUSOS')."""

    PAUSI_SI = 'PAUSI - SI'
    PAUS1_SI_SIN_LICENCIA_1A_OCUPACION_SOLO = 'PAUS1 - SI. Sin licencia 1ª ocupación (Sólo antigüedad = 0)'
    PAUNO_NO = 'PAUNO - NO'
    PAUNC_NO_CON_LICENCIA_FUNCIONAMIENTO_SOLO_ILAE = 'PAUNC - NO. Con licencia funcionamiento (solo ILAE)'
    PAUNS_NO_SIN_LICENCIA_FUNCIONAMIENTO_SOLO_ILAE = 'PAUNS - NO. Sin licencia funcionamiento (solo ILAE locales comerciales e industriales)'
    PAUNC_DATO_NO_CONSTATADO = 'PAUNC - Dato no constatado'
    PAUOT_OTRA_CASUISTICA = 'PAUOT - Otra casuística'


class ProteccionUrbanistica(str, Enum):
    """Sujeción del inmueble a protección urbanística o patrimonial. (RESLARGA.DBF, CLAVE='SIUSUJPROU')."""

    PURSI_SI = 'PURSI - SI'
    PURNC_DATO_NO_CONSTATADO = 'PURNC - Dato no constatado'
    PURNO_NO = 'PURNO - NO'


class UsoSueloNoUrbanizable(str, Enum):
    """Destino permitido en suelo no urbanizable. (RESLARGA.DBF, CLAVE='SIUSUENOUR')."""

    SIUDH_DESTINADOS_EXPLOTACION_AGROPECUARIA_FINC = 'SIUDH - Destinados explotación agropecuaria (fincas rústicas)'
    SIUOS_NO_SUSCEPTIBLES_DE_EXPLOTACION_AGROPECUA = 'SIUOS - No susceptibles de explotación agropecuaria'


class ConstruidoNormativaAnterior(str, Enum):
    """Conformidad con normativa urbanística anterior. (RESLARGA.DBF, CLAVE='SIUNORANTE')."""

    SI_EL_INMUEBLE_SE_CONSTRUYO_DE_ACUERDO = 'SI - El inmueble se construyó de acuerdo con una normativa anterior a la vigente.'
    DESCO_SE_DESCONOCE_SI_EL_INMUEBLE_FUE = 'DESCO - Se desconoce si el inmueble fue construido de acuerdo con una normativa anterior a la vigente.'


class SituacionFueraOrdenacion(str, Enum):
    """Indica si el inmueble se encuentra fuera de ordenación. (RESLARGA.DBF, CLAVE='FUERAORDEN')."""

    SI_EL_INMUEBLE_ESTA_FUERA_DE_ORDENACION = 'SI - El inmueble está fuera de ordenación.'
    NO = 'NO - No.'


class DisconformidadUsos(str, Enum):
    """Indica si existe disconformidad de usos urbanísticos. (RESLARGA.DBF, CLAVE='DISCONUSOS')."""

    SI_EL_INMUEBLE_ESTA_EN_SITUACION_DE = 'SI - El inmueble está en situación de uso disconforme. Se considera que la no adecuación descrita no incide sobre el valor de tasación adoptado.'
    NO = 'NO - No.'


class DisconformidadVolumen(str, Enum):
    """Indica si existe disconformidad de volumen edificatorio. (RESLARGA.DBF, CLAVE='DISVOLUMEN')."""

    SI_EL_INMUEBLE_ESTA_EN_SITUACION_DE = 'SI - El inmueble está en situación de volumen disconforme. Se considera que la no adecuación descrita no incide sobre el valor de tasación adoptado.'
    NO = 'NO - No.'


class PlaneamientoEstudioDetalle(str, Enum):
    """Estado del Estudio de Detalle. (RESLARGA.DBF, CLAVE='SIUSUED')."""

    SIUAQ_NO_NECESARIO = 'SIUAQ - No necesario'
    SIUAW_NECESARIO_SIN_REDACTAR = 'SIUAW - Necesario. Sin redactar'
    SIUWS_NECESARIO_REDACTADO = 'SIUWS - Necesario. Redactado'
    SIUOJ_NECESARIO_APROBACION_INICIAL = 'SIUOJ - Necesario. Aprobación Inicial'
    SIULL_NECESARIO_APROBACION_PROVISIONAL = 'SIULL - Necesario. Aprobación Provisional'
    SIUOP_NECESARIO_APROBACION_DEFINITIVA = 'SIUOP - Necesario. Aprobación Definitiva'


class PlaneamientoPAU(str, Enum):
    """Estado del Programa de Actuación Urbanística (PAU). (RESLARGA.DBF, CLAVE='SIUSUPAU')."""

    SIUJX_NO_NECESARIO = 'SIUJX - No necesario'
    SIUHZ_NECESARIO_SIN_REDACTAR = 'SIUHZ - Necesario. Sin redactar'
    SIUZH_NECESARIO_REDACTADO = 'SIUZH - Necesario. Redactado'
    SIUJC_NECESARIO_APROBACION_INICIAL = 'SIUJC - Necesario. Aprobación Inicial'
    SIUCJ_NECESARIO_APROBACION_PROVISIONAL = 'SIUCJ - Necesario. Aprobación Provisional'
    SIUOQ_NECESARIO_APROBACION_DEFINITIVA = 'SIUOQ - Necesario. Aprobación Definitiva'


class PlaneamientoCompensacion(str, Enum):
    """Estado del Proyecto de Compensación / Reparcelación. (RESLARGA.DBF, CLAVE='SIUSUPC')."""

    SIUYY_NO_NECESARIO = 'SIUYY - No necesario'
    SIUHH_NECESARIO_SIN_REDACTAR = 'SIUHH - Necesario. Sin redactar'
    SIUWQ_NECESARIO_REDACTADO = 'SIUWQ - Necesario. Redactado'
    SIUVV_NECESARIO_APROBACION_INICIAL = 'SIUVV - Necesario. Aprobación Inicial'
    SIUXZ_NECESARIO_APROBACION_PROVISIONAL = 'SIUXZ - Necesario. Aprobación Provisional'
    SIUJJ_NECESARIO_APROBACION_DEFINITIVA = 'SIUJJ - Necesario. Aprobación Definitiva'


class PlaneamientoPERI(str, Enum):
    """Estado del Plan Especial de Reforma Interior (PERI). (RESLARGA.DBF, CLAVE='SIUSUPERI')."""

    SIUNN_NO_NECESARIO = 'SIUNN - No necesario'
    SIUED_NECESARIO_SIN_REDACTAR = 'SIUED - Necesario. Sin redactar'
    SIUSV_NECESARIO_REDACTADO = 'SIUSV - Necesario. Redactado'
    SIUXX_NECESARIO_APROBACION_INICIAL = 'SIUXX - Necesario. Aprobación Inicial'
    SIUZZ_NECESARIO_APROBACION_PROVISIONAL = 'SIUZZ - Necesario. Aprobación Provisional'
    SIUMA_NECESARIO_APROBACION_DEFINITIVA = 'SIUMA - Necesario. Aprobación Definitiva'


class PlaneamientoPlanParcial(str, Enum):
    """Estado del Plan Parcial. (RESLARGA.DBF, CLAVE='SIUSUPP')."""

    SIUQO_NO_NECESARIO = 'SIUQO - No necesario'
    SIUPQ_NECESARIO_SIN_REDACTAR = 'SIUPQ - Necesario. Sin redactar'
    SIUQP_NECESARIO_REDACTADO = 'SIUQP - Necesario. Redactado'
    SIUEW_NECESARIO_APROBACION_INICIAL = 'SIUEW - Necesario. Aprobación Inicial'
    SIUWE_NECESARIO_APROBACION_PROVISIONAL = 'SIUWE - Necesario. Aprobación Provisional'
    SIUHD_NECESARIO_APROBACION_DEFINITIVA = 'SIUHD - Necesario. Aprobación Definitiva'


class PlaneamientoUrbanizacion(str, Enum):
    """Estado del Proyecto de Urbanización. (RESLARGA.DBF, CLAVE='SIUSUPU')."""

    SIUGA_NO_NECESARIO = 'SIUGA - No necesario'
    SIUHB_NECESARIO_SIN_REDACTAR = 'SIUHB - Necesario. Sin redactar'
    SIUBH_NECESARIO_REDACTADO = 'SIUBH - Necesario. Redactado'
    SIUMZ_NECESARIO_APROBACION_INICIAL = 'SIUMZ - Necesario. Aprobación Inicial'
    SIUZM_NECESARIO_APROBACION_PROVISIONAL = 'SIUZM - Necesario. Aprobación Provisional'
    SIUNZ_NECESARIO_APROBACION_DEFINITIVA = 'SIUNZ - Necesario. Aprobación Definitiva'


class PlaneamientoOtrosInstrumentos(str, Enum):
    """Estado de otros instrumentos de planeamiento de desarrollo. (RESLARGA.DBF, CLAVE='SIUSUOTRO')."""

    SIUZN_NO_NECESARIO = 'SIUZN - No necesario'
    SIUKA_NECESARIO_SIN_REDACTAR = 'SIUKA - Necesario. Sin redactar'
    SIUAK_NECESARIO_REDACTADO = 'SIUAK - Necesario. Redactado'
    SIUKQ_NECESARIO_APROBACION_INICIAL = 'SIUKQ - Necesario. Aprobación Inicial'
    SIUQK_NECESARIO_APROBACION_PROVISIONAL = 'SIUQK - Necesario. Aprobación Provisional'
    SIUXJ_NECESARIO_APROBACION_DEFINITIVA = 'SIUXJ - Necesario. Aprobación Definitiva'


class RegimenProteccionPublica(str, Enum):
    """Régimen de protección pública (VPO / VPP / precio limitado). (RESLARGA.DBF, CLAVE='PROTEPUBLI')."""

    NO = 'NO - NO.'
    SIVPE_SI_LIMITADO_PRECIO_DE_VENTA_VPP = 'SIVPE - SI. Limitado precio de venta. VPP E (Vivienda protegida de Régimen especial)'
    SIVPG_SI_LIMITADO_PRECIO_DE_VENTA_VPP = 'SIVPG - SI. Limitado precio de venta. VPP G (Vivienda protegida de Régimen General)'
    SIVPT_SI_LIMITADO_PRECIO_DE_VENTA_VPT = 'SIVPT - SI. Limitado precio de venta. VPT (Vivienda protegida de Precio Concertado)'
    SIVPO_SI_LIMITADO_PRECIO_DE_VENTA_ADQUISICION = 'SIVPO - SI. Limitado precio de venta. Adquisición de viviendas existentes o usadas (VPO régimen estatal del 78 construidas como libres que posteriormente solicitan la calificación)'
    SINOL_SI_NO_VIGENTE_O_NO_LIMITADO = 'SINOL - SI. No vigente o no limitado precio de venta.'
    IMPDE_DATO_IMPRECISO_VPO_REGIMEN_DESCONOCIDO = 'IMPDE - Dato Impreciso. VPO régimen desconocido.'
    IMPSO_DATO_IMPRECISO_SE_SOSPECHA_ES_VPO = 'IMPSO - Dato Impreciso. Se sospecha es VPO.'


class TipoTasacionBE2014(str, Enum):
    """Tipo de tasación según metodología ECO / Banco de España 2014. (RESLARGA.DBF, CLAVE='TIPOTA2014')."""

    COD_111_TASACION_COMPLETA_METODOLOGIA_ECO_FINALI = '111 - Tasación Completa (Metodología ECO - Finalidad A - Con visita interior)'
    COD_112_TASACION_COMPLETA_METODOLOGIA_ECO_FINALI = '112 - Tasación Completa (Metodología ECO - Finalidad BCD)'
    COD_113_TASACION_COMPLETA_METODOLOGIA_ECO_FINALI = '113 - Tasación Completa (Metodología ECO - Finalidad A - Sin visita interior)'
    COD_120_TASACION_COMPLETA_OTRAS_METODOLOGIAS = '120 - Tasación Completa (Otras Metodologías)'
    COD_200_MODELOS_AUTOMATICOS_DE_VALORACION_AVM = '200 - Modelos Automáticos de Valoración (AVM)'
    COD_300_INTERNET = '300 - Internet'
    COD_400_ACTUALIZACION_DE_TASACIONES = '400 - Actualización de Tasaciones'
    COD_500_VALORACION_INTERMEDIA_DE_OBRA_VIO = '500 - Valoración Intermedia de Obra (VIO)'
    COD_600_RESTO = '600 - Resto'


class MetodoValoracionBE(str, Enum):
    """Método de valoración aplicado (Coste, Comparación, Residual, Actualización, VML). (RESLARGA.DBF, CLAVE='TIPOMODEBE')."""

    C_COSTE = 'C - Coste'
    M_COMPARACION = 'M - Comparación'
    V_VALOR_MAXIMO_LEGAL = 'V - Valor Máximo Legal'
    RN_ACTUALIZACION_DE_RENTAS_CON_CONTRATO_SIN = 'RN - Actualización de Rentas con contrato sin mercado de Alquiler'
    MA_ACTUALIZACION_DE_RENTAS_AC_MERCADO_ALQUI = 'MA - Actualización de Rentas. Ac. Mercado Alquiler'
    RE_ACTUALIZACION_DE_RENTAS_AC_EXPLOTACION_E = 'RE - Actualización de Rentas. Ac. Explotación Económica'
    OM_OTROS = 'OM - Otros'
    SE_RESIDUAL_ESTATICO = 'SE - Residual Estático'
    SD_RESIDUAL_DINAMICO = 'SD - Residual Dinámico'
    DE_DERECHO_REAL = 'DE - Derecho Real'


class TipoClienteBE2014(str, Enum):
    """Tipo de cliente solicitante según Banco de España 2014. (RESLARGA.DBF, CLAVE='TIPOCL2014')."""

    COD_1_BANCOS = '1 - Bancos'
    COD_2_CAJAS_DE_AHORRO = '2 - Cajas de ahorro'
    COD_3_COOPERATIVAS_DE_CREDITO = '3 - Cooperativas de crédito'
    COD_4_ESTABLECIMIENTOS_FINANCIEROS_DE_CREDITO = '4 - Establecimientos financieros de crédito y sociedades de garantía recíproca'
    COD_5_ENTIDADES_ASEGURADORAS = '5 - Entidades aseguradoras'
    COD_6_ADMINISTRACIONES_Y_ORGANISMOS_PUBLICOS = '6 - Administraciones y organismos públicos'
    COD_7_INSTITUCIONES_DE_INVERSION_COLECTIVA_INM = '7 - Instituciones de inversión colectiva inmobiliaria'
    COD_8_FONDOS_DE_PENSIONES = '8 - Fondos de pensiones'
    COD_9_SOCIEDADES_DE_GESTION_DE_ACTIVOS = '9 - Sociedades de gestión de activos'
    COD_10_OTRAS_PERSONAS_JURIDICAS = '10 - Otras personas jurídicas'
    COD_11_PERSONAS_FISICA = '11 - Personas física'


class OtrosBienesTasadosBE(str, Enum):
    """Clasificación de otros bienes tasados Banco de España. (RESLARGA.DBF, CLAVE='OTRTASEBE')."""

    VACIO_NO_PROCEDE = '(vacío) - No procede'
    OBINM_OTROS_BIENES_INMUEBLES = 'OBINM - Otros bienes inmuebles'
    MAQUI_MAQUINARIA_INSTALACIONES_Y_OTROS_BIENES = 'MAQUI - Maquinaria, instalaciones y otros bienes muebles corporales'
    EMPRE_EMPRESAS = 'EMPRE - Empresas'
    FONDO_FONDOS_DE_COMERCIO_ACTIVOS_INMATERIALES = 'FONDO - Fondos de comercio, activos inmateriales, opciones, derechos y otros'
    PATRI_PATRIMONIOS = 'PATRI - Patrimonios'


class CautelaCondicionanteAEV(str, Enum):
    """Categorías de cautelas condicionantes AEV. (RESLARGA.DBF, CLAVE='CAUTCONAEV')."""

    ID_CAUTELA_DERIVADA_DE_UN_PROBLEMA_RELATIVO = 'ID - Cautela derivada de un problema relativo a la identificación del inmueble.'
    CP_CAUTELA_DERIVADA_DE_LA_IMPOSIBILIDAD_DE = 'CP - Cautela derivada de la imposibilidad de llevar a cabo alguna comprobación ligada a la inspección física del inmueble.'
    DR_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'DR - Cautela derivada de la ausencia de documentación registral adecuada o suficiente.'
    DUE_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'DUE - Cautela derivada de la ausencia de documentación relativa al uso o explotación del inmueble.'
    DPO_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'DPO - Cautela derivada de la ausencia de documentación relativa al proyecto o la obra.'
    ODC_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'ODC - Cautela derivada de la ausencia de algún otro tipo de documentación o comprobación.'
    DIF_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'DIF - Cautela derivada de la existencia de diferencias entre la realidad observada y lo indicado en la documentación disponible.'
    URB_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'URB - Cautela derivada de la existencia de alguna situación urbanística reseñable.'
    OTR_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'OTR - Cautela derivada de la existencia de otro tipo de situaciones o circunstancias reseñables.'
    CND_CAUTELA_DE_CODIGO_GENERICO = 'CND - Cautela de código genérico'
    MER_CAUTELA_DERIVADA_DE_SITUACIONES_DE_MERCA = 'MER - Cautela derivada de situaciones de mercado'


class CautelaAdvertenciaAEV(str, Enum):
    """Categorías de cautelas de advertencia AEV. (RESLARGA.DBF, CLAVE='CAUTADVAEV')."""

    DUE_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'DUE - Cautela derivada de la ausencia de documentación relativa al uso o explotación del inmueble.'
    DPO_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'DPO - Cautela derivada de la ausencia de documentación relativa al proyecto o la obra.'
    ODC_CAUTELA_DERIVADA_DE_LA_AUSENCIA_DE = 'ODC - Cautela derivada de la ausencia de algún otro tipo de documentación o comprobación.'
    DIF_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'DIF - Cautela derivada de la existencia de diferencias entre la realidad observada y lo indicado en la documentación disponible.'
    URB_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'URB - Cautela derivada de la existencia de alguna situación urbanística reseñable.'
    OTR_CAUTELA_DERIVADA_DE_LA_EXISTENCIA_DE = 'OTR - Cautela derivada de la existencia de otro tipo de situaciones o circunstancias reseñables.'
    MER_CAUTELA_DERIVADA_DE_SITUACIONES_DE_MERCA = 'MER - Cautela derivada de situaciones de mercado'
    ADV_CAUTELA_DE_CODIGO_GENERICO = 'ADV - Cautela de código genérico'


class SituacionArrendamiento(str, Enum):
    """Situación de arrendamiento y documentación disponible. (RESLARGA.DBF, CLAVE='ALQUILADO')."""

    DICON_DISPONEMOS_DE_CONTRATO_Y_RECIBO = 'DICON - Disponemos de contrato y recibo'
    COREC_CONOCEMOS_RENTA_Y_CONDICIONES_NO_DISPONE = 'COREC - Conocemos renta y condiciones. No disponemos de contrato ni recibo.'
    NIREN_NI_RENTA_NI_CONTRATO_NI_RECIBO = 'NIREN - Ni renta ni contrato ni recibo'
    NOCON_NO_CONTRATO_SI_RECIBO_Y_DURACION = 'NOCON - No contrato si recibo y duración'
    SICON_SI_CONTRATO_NO_RECIBO = 'SICON - Si contrato no recibo'
    INQUI_INQUILINO_COMPRA_INMUEBLE = 'INQUI - Inquilino compra inmueble'
    COIND_CONTRATO_INDEFINIDO_SIN_ACT_RENTAS = 'COIND - Contrato indefinido sin act. Rentas'


class LicenciaObras(str, Enum):
    """Estado de la licencia de obras. (RESLARGA.DBF, CLAVE='LICOBRAS')."""

    SINOC_SI_NO_CONDICIONADA_O_CONDICIONADA_LEVE = 'SINOC - SI. No condicionada o condicionada leve'
    SICOG_SI_CONDICIONADA_GRAVE = 'SICOG - SI. Condicionada grave'
    NOPUE_NO_PUEDE_SER_CONCEDIDA = 'NOPUE - NO. Puede ser concedida'
    NOPSC_NO_NO_PUEDE_SER_CONCEDIDA = 'NOPSC - NO. No puede ser concedida'
    OTRAC_OTRA_CASUIISTICA = 'OTRAC - Otra casuiística'


class LicenciaFuncionamiento(str, Enum):
    """Estado de la licencia de actividad / funcionamiento. (RESLARGA.DBF, CLAVE='LICEFUNCIO')."""

    LICSI_SI = 'LICSI - SI'
    LICNO_NO_PUEDE_CONCEDERSE = 'LICNO - NO. Puede concederse'
    LINOP_NO_NO_PUEDE_CONCEDERSE = 'LINOP - NO. No puede concederse'
    LIOTC_OTRA_CASUIISTICA = 'LIOTC - Otra casuiística'


class ProyectoObra(str, Enum):
    """Disponibilidad y visado del proyecto de obra. (RESLARGA.DBF, CLAVE='PROYOBRA')."""

    SIVIS_SI_VISADO = 'SIVIS - SI. Visado'
    SNVIS_SI_NO_VISADO_O_INCOMPLETO = 'SNVIS - SI. No visado o incompleto'
    NOEIV_NO = 'NOEIV - NO'
    OTCSU_OTRA_CASUIISTICA = 'OTCSU - Otra casuiística'


class CertificacionObras(str, Enum):
    """Disponibilidad de certificación de obra. (RESLARGA.DBF, CLAVE='CERTIOBRAS')."""

    SICAR_SI = 'SICAR - SI'
    NOCAR_NO = 'NOCAR - NO'
    VACIO_OTRA_CASUIISTICA = '(vacío) - Otra casuiística'


class ContratoObra(str, Enum):
    """Disponibilidad de contrato de obra. (RESLARGA.DBF, CLAVE='CONTRAOBRA')."""

    SCONT_SI = 'SCONT - SI'
    NCONT_NO = 'NCONT - NO'
    COCAS_OTRA_CASUIISTICA = 'COCAS - Otra casuiística'


class SeguroDecenalCivil(str, Enum):
    """Disponibilidad de seguro decenal / responsabilidad civil. (RESLARGA.DBF, CLAVE='SEGURCIVIL')."""

    SEGSI_SI = 'SEGSI - SI'
    SEGNO_NO = 'SEGNO - NO'
    SEGOC_OTRA_CASUIISTICA = 'SEGOC - Otra casuiística'


class IdentificacionSuperficies(str, Enum):
    """Coincidencia de superficies física, registral y catastral. (RESLARGA.DBF, CLAVE='IDFIRECASU')."""

    COINC_COINCIDE_LA_SUPERFICIE_EDIFICADA_Y_LA = 'COINC - Coincide la superficie edificada y la de la parcela'
    A_4LE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'A<4LE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación < 4 años legalizable'
    A_4NL_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'A<4NL - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación < 4 años no legalizable.'
    A_4SE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'A>4SE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación > 4 años sin expediente sancionador.'
    A_4CE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'A>4CE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación > 4 años con expediente sancionador'
    N_4LE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'N<4LE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación < 4 años legalizable'
    N_4NL_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'N<4NL - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación < 4 años no legalizable'
    N_4SE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'N>4SE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación > 4 años sin expediente sancionador'
    N_4CE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'N>4CE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad ampliación > 4 años con expediente sancionador'
    ESLEG_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'ESLEG - No coincide la superficie edificada en un % mayor del justificable. Entreplanta o sótano legalizable (solo locales y naves)'
    ESNLE_NO_COINCIDE_LA_SUPERFICIE_EDIFICADA_EN = 'ESNLE - No coincide la superficie edificada en un % mayor del justificable. Entreplanta o sótano no legalizable (solo locales y naves).'
    MSUPA_NO_COINCIDE_SUPERFICIE_PARCELA_JUSTIFICA = 'MSUPA - No coincide superficie parcela % > justificable. Mayor superficie parcela.'
    MSUPE_NO_COINCIDE_NI_SUPERFICIE_DE_PARCELA = 'MSUPE - No coincide ni superficie de parcela ni edificada en % > justificable. Mayor superficie parcela y edificada.'
    NSUPA_NO_CONSTA_LA_SUPERFICIE_LA_SUPERFICIE = 'NSUPA - No consta la superficie. La superficie de parcela'
    NSUED_NO_CONSTA_LA_SUPERFICIE_LA_SUPERFICIE = 'NSUED - No consta la superficie. La superficie edificada'
    NSUPE_NO_CONSTA_LA_SUPERFICIE_NI_LA = 'NSUPE - No consta la superficie. Ni la superficie edificada ni la de parcela'


class IdentificacionLinderos(str, Enum):
    """Coincidencia de linderos físico, registral y catastral. (RESLARGA.DBF, CLAVE='IDFIRECALI')."""

    COINC_COINCIDEN = 'COINC - Coinciden'
    DUDID_NO_COINCIDEN_O_IMPRECISOS_DUDAS_IDENTIFI = 'DUDID - No coinciden o imprecisos. Dudas identificación.'
    NODSI_NO_COINCIDEN_O_IMPRECISOS_NO_DUDAS = 'NODSI - No coinciden o imprecisos. No dudas identificación. Sin referencia catastral'
    NODCO_NO_COINCIDEN_O_IMPRECISOS_NO_DUDAS = 'NODCO - No coinciden o imprecisos. No dudas identificación. Con referencia catastral'


class IdentificacionLocalizacion(str, Enum):
    """Coincidencia de localización física, registral y catastral. (RESLARGA.DBF, CLAVE='IDFIRECALO')."""

    COINC_COINCIDEN_O_NO_COINCIDEN_PERO_SE = 'COINC - Coinciden o no coinciden pero se han comprobado fehacientemente el cambio de denominación'
    DUDID_NO_COINCIDEN_Y_O_SON_IMPRECISOS = 'DUDID - No coinciden y/o son imprecisos. Dudas identificación.'
    NODSI_NO_COINCIDEN_Y_O_SON_IMPRECISOS = 'NODSI - No coinciden y/o son imprecisos. No dudas identificación. Sin referencia catastral.'
    NODCO_NO_COINCIDEN_Y_O_SON_IMPRECISOS = 'NODCO - No coinciden y/o son imprecisos. No dudas identificación. Con referencia catastral.'


class IdentificacionDescripcion(str, Enum):
    """Coincidencia de descripción física, registral y catastral. (RESLARGA.DBF, CLAVE='IDFIRECADE')."""

    COINC_COINCIDE = 'COINC - Coincide'
    DUDID_NO_COINCIDEN_O_IMPRECISOS_DUDAS_IDENTIFI = 'DUDID - No coinciden o imprecisos. Dudas identificación'
    NODUD_NO_COINCIDEN_O_IMPRECISOS_NO_DUDAS = 'NODUD - No coinciden o imprecisos. No dudas identificación'


class ComprobacionLinderos(str, Enum):
    """Resultado de comprobación de linderos. (RESLARGA.DBF, CLAVE='LINDEROS')."""

    NODES_NO_SE_DESCRIBEN_LINDEROS_COMPROBABLES_EN = 'NODES - No se describen linderos comprobables en la documentación aportada'
    NOCOI_LOS_LINDEROS_DESCRITOS_EN_DOCUMENTACION = 'NOCOI - Los linderos descritos en documentación no coinciden con los comprobados por el tasador'
    SICOI_LOS_LINDEROS_DESCRITOS_EN_DOCUMENTACION = 'SICOI - Los linderos descritos en documentación si coinciden con los comprobados por el tasador'


class UnidadesRegistralesFuncionales(str, Enum):
    """Existencia de varias unidades registrales o funcionales. (RESLARGA.DBF, CLAVE='VAUNREGFUN')."""

    NO = 'NO - NO'
    SRECO_SI_REGISTRALES_ES_POSIBLE_DESGLOSAR_SUS = 'SRECO - SI. Registrales. Es posible desglosar sus valores. Coinciden unidades registrales con funcionales.'
    SREUF_SI_REGISTRALES_ES_POSIBLE_DESGLOSAR_SUS = 'SREUF - SI. Registrales. Es posible desglosar sus valores. Es una unidad funcional.'
    SREUA_SI_REGISTRALES_ES_POSIBLE_DESGLOSAR_SUS = 'SREUA - SI. Registrales. Es posible desglosar sus valores. Unidad funcional arrendada.'
    SREGT_SI_REGISTRALES_ES_POSIBLE_DESGLOSAR_SUS = 'SREGT - SI. Registrales. Es posible desglosar sus valores. Garaje y/o trastero no anexo.'
    SRNDS_SI_REGISTRALES_NO_ES_POSIBLE_DESGLOSAR = 'SRNDS - SI. Registrales. No es posible desglosar sus valores. Por desconocer la situación exacta de cada unidad.'
    SRNDA_SI_REGISTRALES_NO_ES_POSIBLE_DESGLOSAR = 'SRNDA - SI. Registrales. No es posible desglosar sus valores. Por depreciarse si se agrega.'
    SFDES_SI_FUNCIONALES_ES_POSIBLE_DESGLOSAR_SUS = 'SFDES - SI. Funcionales. Es posible desglosar sus valores.'
    SFDGA_SI_FUNCIONALES_ES_POSIBLE_DESGLOSAR_SUS = 'SFDGA - SI. Funcionales. Es posible desglosar sus valores, Garaje y/o trastero anexo.'
    SREFU_SI_REGISTRALES_Y_FUNCIONALES_ES_POSIBLE = 'SREFU - SI. Registrales y Funcionales. Es posible desglosar sus valores.'


class DocumentacionContable(str, Enum):
    """Disponibilidad de documentación contable. (RESLARGA.DBF, CLAVE='DOCUCONTAB')."""

    SILEG_SI_SI_LEGAL_DE_LOS_2 = 'SILEG - SI. Si, legal de los 2 años anteriores o previsiones últimos 3 años para distinto de terminado o antigüedad < 2 años'
    SNOLE_SI_SI_PERO_NO_LEGAL_DE = 'SNOLE - SI. Si pero no legal de los 2 años anteriores o no previsiones de los últimos 3 años para distinto de terminado o antigüedad < 2 años'
    NOLEG_NO = 'NOLEG - NO'
    DOOCA_OTRA_CASUIISTICA = 'DOOCA - Otra casuiística'


class DocumentacionAprovechamientoUrb(str, Enum):
    """Disponibilidad de documentación de aprovechamiento urbanístico. (RESLARGA.DBF, CLAVE='DAPROURBAN')."""

    DACOM_COMPLETA = 'DACOM - Completa'
    DAUNO_NO = 'DAUNO - NO'


class DocumentacionDerechosRiego(str, Enum):
    """Disponibilidad de documentación de derechos de riego. (RESLARGA.DBF, CLAVE='DDERERIEGO')."""

    DDCOM_COMPLETA = 'DDCOM - Completa'
    DDNOC_NO_O_INCOMPLETA = 'DDNOC - No o incompleta'


class DocumentacionEstatutos(str, Enum):
    """Disponibilidad de estatutos de comunidad / división horizontal. (RESLARGA.DBF, CLAVE='DESTATUTOS')."""

    DESCO_COMPLETA = 'DESCO - Completa'
    DESIN_NO_O_INCOMPLETA = 'DESIN - No o incompleta'


class DocumentacionRegimenExplotacion(str, Enum):
    """Disponibilidad de documentación de régimen de explotación. (RESLARGA.DBF, CLAVE='DREGEXPLOT')."""

    DRECO_COMPLETA = 'DRECO - Completa'
    DRENO_NO_O_INCOMPLETA = 'DRENO - No o incompleta'


class DocumentacionRendimientos(str, Enum):
    """Disponibilidad de documentación de rendimientos. (RESLARGA.DBF, CLAVE='DRENDIMIEN')."""

    DRCOM_COMPLETA = 'DRCOM - Completa'
    DRNOC_NO_O_INCOMPLETA = 'DRNOC - No o incompleta'


class TipoCalefaccionInforme(str, Enum):
    """Tipo de calefacción en UINFORME.TIPOCALEF C(5) (RESRAPID.DBF, CLAVE='CALEFACC')."""

    CEN_CENTRALIZADA = 'CEN - Centralizada'
    IND_INDIVIDUAL = 'IND - Individual'
    NOD_NO_DISPONE = 'NOD - No Dispone'


class ContratoArrendamiento(str, Enum):
    """Existencia de contrato de arrendamiento en IDENTI1.CONTARREND C(2) (RESRAPID.DBF, CLAVE='CONTARREND')."""

    COD_01_SI_SOBRE_LA_TOTALIDAD_DEL_INMUEBLE = '01 - SI SOBRE LA TOTALIDAD DEL INMUEBLE'
    COD_02_NO_CONTRATO_PERO_SI_COMPROMISO_DE = '02 - NO CONTRATO PERO SI COMPROMISO DE FIRMA CONTRATO'
    COD_03_NO = '03 - NO'


class EstadoEdificacionUso(str, Enum):
    """Estado de edificación/uso en IDENTIF.ESTADOTAS y UNID.ESTADOUSO C(1) (RESRAPID.DBF, CLAVE='ESTADOUSO')."""

    T_TERMINADO = 'T - Terminado'
    C_CONSTRUCCION = 'C - Construcción'
    R_REHABILITACION = 'R - Rehabilitación'


class TipoDatoRegistral(str, Enum):
    """Tipo de dato registral en IDENTIF.TIPDATREGI N(1) (RESRAPID.DBF, CLAVE='TIPDATREGI')."""

    COD_1_DATOS_REGISTRALES = '1 - Datos registrales'
    COD_2_DIVISION_HORIZONTAL = '2 - División horizontal'
    COD_3_NOORDEN_PROYECTO = '3 - NºOrden Proyecto'


class OcupadoInmueble(str, Enum):
    """Situación de ocupación en GDOCLEG.OCUPADO N(1) (RESRAPID.DBF, CLAVE='Ocupado')."""

    COD_1_SI = '1 - Si'
    COD_0_NO = '0 - No'
    COD_2_SE_DESCONOCE = '2 - Se desconoce'


class TipologiaAevVivienda(str, Enum):
    """Tipología AEV vivienda en TESTIGOD.TIPOLOAEV C(2) (RESRAPID.DBF, CLAVE='TIPOLOAEV')."""

    V1_UNIFAMILIAR_AISLADA = 'V1 - Unifamiliar Aislada'
    V2_UNIFAMILIAR_PAREADA = 'V2 - Unifamiliar Pareada'
    V3_UNIFAMILIAR_ADOSADA = 'V3 - Unifamiliar Adosada'
    V4_PLURIFAMILIAR_BLOQUE_ABIERTO = 'V4 - Plurifamiliar Bloque abierto'
    V5_PLURIFAMILIAR_MANZANA_CERRADA = 'V5 - Plurifamiliar Manzana cerrada'


class TipologiaAevGaraje(str, Enum):
    """Tipología AEV garaje en TESTIGOD.TIPOLOAEV C(2) (RESRAPID.DBF, CLAVE='TIPOLOAEVG')."""

    G1_PLAZA_DE_APARCAMIENTO_PARTE_DE_UN = 'G1 - Plaza de aparcamiento parte de un local de garaje.'
    G2_LOCAL_DE_APARCAMIENTO_SIN_DIVISION_EN = 'G2 - Local de aparcamiento sin división en plazas independientes.'
    G3_LOCAL_DE_APARCAMIENTO_SIN_DIVISION_EN = 'G3 - Local de aparcamiento sin división en plazas que es edificio completo'
    G4_PLAZA_DE_APARCAMIENTO_EN_SUPERFICIE_EXTE = 'G4 - Plaza de aparcamiento en superficie exterior'


class EmplazamientoVial(str, Enum):
    """Tipo de dato de emplazamiento en IDENTIF.DATO1ID..4ID y TESTIGO.DATO1ID C(5) (RESRAPID.DBF, CLAVE='emplazamie')."""

    PK_P_K = 'PK - P.k.'
    NR_NO = 'NR - Nº'
    BL_BLOQUE = 'BL - Bloque'
    PO_PORTAL = 'PO - Portal'
    ES_ESCALERA = 'ES - Escalera'
    PL_PLANTA = 'PL - Planta'
    PI_PISO = 'PI - Piso'
    PT_PUERTA = 'PT - Puerta'
    PA_PARCELA = 'PA - Parcela'
    NA_NAVE = 'NA - Nave'
    OF_OFICINA = 'OF - Oficina'
    VI_VIVIENDA = 'VI - Vivienda'
    LO_LOCAL = 'LO - Local'
    AP_APARTAMENTO = 'AP - Apartamento'
    AD_ADOSADO = 'AD - Adosado'
    AT_ATICO = 'AT - Ático'
    CA_CASERIO = 'CA - Caserío'
    CH_CHALET = 'CH - Chalet'
    DU_DUPLEX = 'DU - Dúplex'
    ED_EDIFICIO = 'ED - Edificio'
    EST_ESTUDIO = 'EST - Estudio'
    FI_FINCA = 'FI - Finca'
    URB_URBANIZACION = 'URB - Urbanización'
    TE_TERRENO = 'TE - Terreno'
    SOLAR = 'SOLAR - Solar'
    TERRE_TERRENO = 'TERRE - Terreno'
    POLIG_POLIGONO = 'POLIG - Polígono'
    MANZA_MANZANA = 'MANZA - Manzana'
    SECTO_SECTOR = 'SECTO - Sector'
    CSA_CASA = 'CSA - Casa'
    DT_DPTO = 'DT - Dpto.'
    LTE_LOTE = 'LTE - Lote'
    SI_SITIO = 'SI - Sitio'
    PZG = 'Pzg - PZG'
    PARA_PARADERO = 'Para - PARADERO'
    KM_KILOMETRO = 'Km - KILÓMETRO'
    TRA_TRASTERO = 'TRA - Trastero'


class AireAcondicionadoInforme(str, Enum):
    """Aire acondicionado en UINFORME.AIREACOND C(5) (códigos DATOSAUX:AIREACOND con relleno FoxPro C(5))."""

    COD_01_NO_TIENE = '01 - No Tiene'
    COD_02_INDIVIDUAL = '02 - Individual'
    COD_03_CENTRAL = '03 - Central'


# Metadatos de origen FoxPro por catálogo
TASA_CATALOG_META: dict[str, dict[str, Any]] = {
    'TipoInstrumento': {'source_dbf': 'TIPOINST.DBF', 'code_col': 'TIPOINSTRU', 'dbf_type': 'N', 'dbf_length': 1, 'filter': None, 'count': 5},
    'TipoCalle': {'source_dbf': 'TIPOCALL.DBF', 'code_col': 'CALLEABREV', 'dbf_type': 'C', 'dbf_length': 5, 'filter': None, 'count': 16},
    'TipoViaCatastro': {'source_dbf': 'UT06TVIA.DBF', 'code_col': 'CODIVIA', 'dbf_type': 'C', 'dbf_length': 2, 'filter': None, 'count': 46},
    'GrupoFinalidad': {'source_dbf': 'GRUPFINA.DBF', 'code_col': 'GRUPFINAID', 'dbf_type': 'C', 'dbf_length': 1, 'filter': None, 'count': 5},
    'DisposicionObra': {'source_dbf': 'AUXDISPO.DBF', 'code_col': 'AUXDISPOID', 'dbf_type': 'I', 'dbf_length': 4, 'filter': None, 'count': 6},
    'TipoGastoConstruccion': {'source_dbf': 'auxgasid.dbf', 'code_col': 'AUXGASTOID', 'dbf_type': 'I', 'dbf_length': 4, 'filter': None, 'count': 50},
    'TipoValoracionRustica': {'source_dbf': 'AUXTIPVA.DBF', 'code_col': 'AUXTIPVAID', 'dbf_type': 'I', 'dbf_length': 4, 'filter': None, 'count': 3},
    'CoeficienteHomogeneizacion': {'source_dbf': 'coefke.dbf', 'code_col': 'CLAVE', 'dbf_type': 'C', 'dbf_length': 10, 'filter': None, 'count': 37},
    'TipoIncidencia': {'source_dbf': 'INCIDPER.DBF', 'code_col': 'CLAVE', 'dbf_type': 'C', 'dbf_length': 5, 'filter': None, 'count': 14},
    'TerritorialBancaria': {'source_dbf': 'AUXTERRI.DBF', 'code_col': 'AUXTERRIID', 'dbf_type': 'I', 'dbf_length': 4, 'filter': None, 'count': 22},
    'ZonaIaemi': {'source_dbf': 'IAEMIZON.DBF', 'code_col': 'IDZONA', 'dbf_type': 'C', 'dbf_length': 5, 'filter': None, 'count': 17},
    'TipoUsoPartes': {'source_dbf': 'tipuso.dbf', 'code_col': 'CODIGO', 'dbf_type': 'C', 'dbf_length': 1, 'filter': 'TIPOINSTRU=1 (PARTES)', 'count': 6},
    'TipoUsoEdificios': {'source_dbf': 'tipuso.dbf', 'code_col': 'CODIGO', 'dbf_type': 'C', 'dbf_length': 1, 'filter': 'TIPOINSTRU=2 (EDIFICIOS)', 'count': 6},
    'TipoUsoTerrenos': {'source_dbf': 'tipuso.dbf', 'code_col': 'CODIGO', 'dbf_type': 'C', 'dbf_length': 1, 'filter': 'TIPOINSTRU=3 (TERRENOS)', 'count': 6},
    'TipoUsoFincasRusticas': {'source_dbf': 'tipuso.dbf', 'code_col': 'CODIGO', 'dbf_type': 'C', 'dbf_length': 1, 'filter': 'TIPOINSTRU=4 (FINCAS RUSTICAS)', 'count': 31},
    'TipoUsoOtrasTasaciones': {'source_dbf': 'tipuso.dbf', 'code_col': 'CODIGO', 'dbf_type': 'C', 'dbf_length': 1, 'filter': 'TIPOINSTRU=5 (OTRAS TASACIONES)', 'count': 10},
    'DatosAuxAcristala': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ACRISTALA'", 'count': 4},
    'DatosAuxActividad': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ACTIVIDAD'", 'count': 4},
    'DatosAuxAireacond': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='AIREACOND'", 'count': 3},
    'DatosAuxAparcexter': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='APARCEXTER'", 'count': 2},
    'DatosAuxAparcinter': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='APARCINTER'", 'count': 2},
    'DatosAuxAseos': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ASEOS'", 'count': 3},
    'DatosAuxCaldera': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='CALDERA'", 'count': 3},
    'DatosAuxCalefaccio': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='CALEFACCIO'", 'count': 3},
    'DatosAuxCarpexter': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='CARPEXTER'", 'count': 6},
    'DatosAuxCarpinter': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='CARPINTER'", 'count': 2},
    'DatosAuxCombustiaa': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='COMBUSTIAA'", 'count': 3},
    'DatosAuxCombustibl': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='COMBUSTIBL'", 'count': 6},
    'DatosAuxComunicaci': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='COMUNICACI'", 'count': 6},
    'DatosAuxCubierta': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='CUBIERTA'", 'count': 5},
    'DatosAuxDatostelef': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='DATOSTELEF'", 'count': 1},
    'DatosAuxDestinoact': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='DESTINOACT'", 'count': 3},
    'DatosAuxDisposicio': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='DISPOSICIO'", 'count': 2},
    'DatosAuxDistancias': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='DISTANCIAS'", 'count': 5},
    'DatosAuxEmisoraa': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='EMISORAA'", 'count': 4},
    'DatosAuxEmisorcal': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='EMISORCAL'", 'count': 3},
    'DatosAuxEmplazamie': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='EMPLAZAMIE'", 'count': 13},
    'DatosAuxEntidadfin': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ENTIDADFIN'", 'count': 3},
    'DatosAuxEquipamien': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='EQUIPAMIEN'", 'count': 5},
    'DatosAuxEstadocon': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTADOCON'", 'count': 5},
    'DatosAuxEstadoedi': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTADOEDI'", 'count': 4},
    'DatosAuxEstadotrga': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTADOTRGA'", 'count': 3},
    'DatosAuxEstadoviv': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTADOVIV'", 'count': 5},
    'DatosAuxEstancias': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTANCIAS'", 'count': 11},
    'DatosAuxEstructura': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='ESTRUCTURA'", 'count': 5},
    'DatosAuxFachadprin': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='FACHADPRIN'", 'count': 8},
    'DatosAuxGasnatural': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='GASNATURAL'", 'count': 2},
    'DatosAuxInmobiliar': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='INMOBILIAR'", 'count': 1},
    'DatosAuxInstalext': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='INSTALEXT'", 'count': 5},
    'DatosAuxKwcontrata': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='KWCONTRATA'", 'count': 4},
    'DatosAuxPavimentos': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='PAVIMENTOS'", 'count': 8},
    'DatosAuxPlanta': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='PLANTA'", 'count': 3},
    'DatosAuxPosicion': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='POSICION'", 'count': 4},
    'DatosAuxPuertaent': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='PUERTAENT'", 'count': 3},
    'DatosAuxSeguredi': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='SEGUREDI'", 'count': 2},
    'DatosAuxSegurinter': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='SEGURINTER'", 'count': 2},
    'DatosAuxSitiosinte': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='SITIOSINTE'", 'count': 5},
    'DatosAuxSoctasacio': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='SOCTASACIO'", 'count': 4},
    'DatosAuxTelefono': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TELEFONO'", 'count': 2},
    'DatosAuxTipinstala': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPINSTALA'", 'count': 3},
    'DatosAuxTipmanzana': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPMANZANA'", 'count': 2},
    'DatosAuxTipoaltura': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPOALTURA'", 'count': 8},
    'DatosAuxTipoedifi': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPOEDIFI'", 'count': 4},
    'DatosAuxTipoficina': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPOFICINA'", 'count': 3},
    'DatosAuxTipoplaza': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPOPLAZA'", 'count': 2},
    'DatosAuxTipportal': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPPORTAL'", 'count': 4},
    'DatosAuxTipportero': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TIPPORTERO'", 'count': 4},
    'DatosAuxTransporte': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='TRANSPORTE'", 'count': 7},
    'DatosAuxUsos': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='USOS'", 'count': 5},
    'DatosAuxVentilacio': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "NOMDATO='VENTILACIO'", 'count': 2},
    'AuxTriaNivelYEntorno': {'source_dbf': 'AUXTRIA.DBF', 'code_col': 'TRIVALOR', 'dbf_type': 'C', 'dbf_length': 1, 'filter': "TRITIPO='1'", 'count': 23},
    'AuxTriaSituacionYTipo': {'source_dbf': 'AUXTRIA.DBF', 'code_col': 'TRIVALOR', 'dbf_type': 'C', 'dbf_length': 1, 'filter': "TRITIPO='2'", 'count': 9},
    'AuxTriaCalidadYFachada': {'source_dbf': 'AUXTRIA.DBF', 'code_col': 'TRIVALOR', 'dbf_type': 'C', 'dbf_length': 1, 'filter': "TRITIPO='3'", 'count': 6},
    'TipoInmuebleBE2014': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='TIPOBE2014'", 'count': 29},
    'SituacionPlaneamiento': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUAFEPLAN'", 'count': 16},
    'FinalidadBE': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='FINALIDEBE'", 'count': 12},
    'DocumentacionRegistral': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DREGISTRAL'", 'count': 11},
    'TipoSueloUrbanistico': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUTIPOSUE'", 'count': 3},
    'ClasificacionSueloDetalle': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUCOMPR75'", 'count': 6},
    'ComprobacionAfeccionUrbanistica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUCOMPRO'", 'count': 3},
    'EstadoUrbanizacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUESTAURB'", 'count': 4},
    'EstadoGestionUrbanistica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUGESTION'", 'count': 5},
    'TipoGestionUrbanistica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUQUIGEST'", 'count': 4},
    'AdecuacionOrdenacionUrbanistica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUPARORDE'", 'count': 6},
    'AdecuacionUsosUrbanisticos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUPARUSOS'", 'count': 7},
    'ProteccionUrbanistica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUJPROU'", 'count': 3},
    'UsoSueloNoUrbanizable': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUENOUR'", 'count': 2},
    'ConstruidoNormativaAnterior': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUNORANTE'", 'count': 2},
    'SituacionFueraOrdenacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='FUERAORDEN'", 'count': 2},
    'DisconformidadUsos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DISCONUSOS'", 'count': 2},
    'DisconformidadVolumen': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DISVOLUMEN'", 'count': 2},
    'PlaneamientoEstudioDetalle': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUED'", 'count': 6},
    'PlaneamientoPAU': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUPAU'", 'count': 6},
    'PlaneamientoCompensacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUPC'", 'count': 6},
    'PlaneamientoPERI': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUPERI'", 'count': 6},
    'PlaneamientoPlanParcial': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUPP'", 'count': 6},
    'PlaneamientoUrbanizacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUPU'", 'count': 6},
    'PlaneamientoOtrosInstrumentos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SIUSUOTRO'", 'count': 6},
    'RegimenProteccionPublica': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='PROTEPUBLI'", 'count': 8},
    'TipoTasacionBE2014': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='TIPOTA2014'", 'count': 9},
    'MetodoValoracionBE': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='TIPOMODEBE'", 'count': 10},
    'TipoClienteBE2014': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='TIPOCL2014'", 'count': 11},
    'OtrosBienesTasadosBE': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='OTRTASEBE'", 'count': 6},
    'CautelaCondicionanteAEV': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='CAUTCONAEV'", 'count': 11},
    'CautelaAdvertenciaAEV': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='CAUTADVAEV'", 'count': 8},
    'SituacionArrendamiento': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='ALQUILADO'", 'count': 7},
    'LicenciaObras': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='LICOBRAS'", 'count': 5},
    'LicenciaFuncionamiento': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='LICEFUNCIO'", 'count': 4},
    'ProyectoObra': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='PROYOBRA'", 'count': 4},
    'CertificacionObras': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='CERTIOBRAS'", 'count': 3},
    'ContratoObra': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='CONTRAOBRA'", 'count': 3},
    'SeguroDecenalCivil': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='SEGURCIVIL'", 'count': 3},
    'IdentificacionSuperficies': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='IDFIRECASU'", 'count': 16},
    'IdentificacionLinderos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='IDFIRECALI'", 'count': 4},
    'IdentificacionLocalizacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='IDFIRECALO'", 'count': 4},
    'IdentificacionDescripcion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='IDFIRECADE'", 'count': 3},
    'ComprobacionLinderos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='LINDEROS'", 'count': 3},
    'UnidadesRegistralesFuncionales': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='VAUNREGFUN'", 'count': 10},
    'DocumentacionContable': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DOCUCONTAB'", 'count': 4},
    'DocumentacionAprovechamientoUrb': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DAPROURBAN'", 'count': 2},
    'DocumentacionDerechosRiego': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DDERERIEGO'", 'count': 2},
    'DocumentacionEstatutos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DESTATUTOS'", 'count': 2},
    'DocumentacionRegimenExplotacion': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DREGEXPLOT'", 'count': 2},
    'DocumentacionRendimientos': {'source_dbf': 'RESLARGA.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='DRENDIMIEN'", 'count': 2},
    'TipoCalefaccionInforme': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='CALEFACC' [target C(5)]", 'count': 3},
    'ContratoArrendamiento': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "CLAVE='CONTARREND' [target C(2)]", 'count': 3},
    'EstadoEdificacionUso': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 1, 'filter': "CLAVE='ESTADOUSO' [target C(1)]", 'count': 3},
    'TipoDatoRegistral': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'N', 'dbf_length': 1, 'filter': "CLAVE='TIPDATREGI' [target N(1)]", 'count': 3},
    'OcupadoInmueble': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'N', 'dbf_length': 1, 'filter': "CLAVE='Ocupado' [target N(1)]", 'count': 3},
    'TipologiaAevVivienda': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "CLAVE='TIPOLOAEV' [target C(2)]", 'count': 5},
    'TipologiaAevGaraje': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 2, 'filter': "CLAVE='TIPOLOAEVG' [target C(2)]", 'count': 4},
    'EmplazamientoVial': {'source_dbf': 'RESRAPID.DBF', 'code_col': 'CODIID', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "CLAVE='emplazamie' [target C(5)]", 'count': 37},
    'AireAcondicionadoInforme': {'source_dbf': 'DATOSAUX.DBF', 'code_col': 'CODDATO', 'dbf_type': 'C', 'dbf_length': 5, 'filter': "NOMDATO='AIREACOND' [target C(5)]", 'count': 3},
}


# Mapeo exacto (NombreCatalogo, valor_enum) -> valor original exacto en FoxPro (.dbf)
TASA_RAW_CODE_MAP: dict[tuple[str, str], str | int] = {
    ('TipoInstrumento', '1 - PARTES'): 1,
    ('TipoInstrumento', '2 - EDIFICIOS'): 2,
    ('TipoInstrumento', '3 - TERRENOS'): 3,
    ('TipoInstrumento', '4 - FINCAS RUSTICAS'): 4,
    ('TipoInstrumento', '5 - OTRAS TASACIONES'): 5,
    ('TipoCalle', 'Cl - CALLE'): 'Cl   ',
    ('TipoCalle', 'Av - AVENIDA'): 'Av   ',
    ('TipoCalle', 'Pl - PLAZA'): 'Pl   ',
    ('TipoCalle', 'Po - PASEO'): 'Po   ',
    ('TipoCalle', 'Trv - TRAVESÍA'): 'Trv  ',
    ('TipoCalle', 'Gv - GRAN VÍA'): 'Gv   ',
    ('TipoCalle', 'Via - VÍA'): 'Via  ',
    ('TipoCalle', 'Pje - PASAJE'): 'Pje  ',
    ('TipoCalle', 'Co - CAMINO'): 'Co   ',
    ('TipoCalle', 'Ca - CARRETERA'): 'Ca   ',
    ('TipoCalle', 'Bo - BARRIO'): 'Bo   ',
    ('TipoCalle', 'Col - COLONIA'): 'Col  ',
    ('TipoCalle', 'Gta - GLORIETA'): 'Gta  ',
    ('TipoCalle', 'Urb. - URBANIZ.'): 'Urb. ',
    ('TipoCalle', 'Cllj - CALLEJÓN'): 'Cllj ',
    ('TipoCalle', 'Pbdo - POBLADO'): 'Pbdo ',
    ('TipoViaCatastro', 'AC - ACCESO'): 'AC',
    ('TipoViaCatastro', 'AL - ALAMEDA'): 'AL',
    ('TipoViaCatastro', 'AP - APARTAMENTOS'): 'AP',
    ('TipoViaCatastro', 'AV - AVENIDA'): 'AV',
    ('TipoViaCatastro', 'BA - BARRIADA'): 'BA',
    ('TipoViaCatastro', 'BJ - BAJADA'): 'BJ',
    ('TipoViaCatastro', 'BO - BARRIO'): 'BO',
    ('TipoViaCatastro', 'CL - CALLE'): 'CL',
    ('TipoViaCatastro', 'CM - CAMINO'): 'CM',
    ('TipoViaCatastro', 'CN - CANTON'): 'CN',
    ('TipoViaCatastro', 'CO - CALLEJON'): 'CO',
    ('TipoViaCatastro', 'CP - CAMPA'): 'CP',
    ('TipoViaCatastro', 'CR - CARRETERA'): 'CR',
    ('TipoViaCatastro', 'CS - CASERIO'): 'CS',
    ('TipoViaCatastro', 'CT - CUESTA'): 'CT',
    ('TipoViaCatastro', 'CZ - CALZADA'): 'CZ',
    ('TipoViaCatastro', 'EC - ESCALINATA'): 'EC',
    ('TipoViaCatastro', 'EN - ENSANCHE'): 'EN',
    ('TipoViaCatastro', 'ES - ESTRADA'): 'ES',
    ('TipoViaCatastro', 'EX - EXPLANADA'): 'EX',
    ('TipoViaCatastro', 'FA - FALDA'): 'FA',
    ('TipoViaCatastro', 'GP - GRUPO'): 'GP',
    ('TipoViaCatastro', 'JD - JARDIN'): 'JD',
    ('TipoViaCatastro', 'LU - LUGAR'): 'LU',
    ('TipoViaCatastro', 'MC - MERCADO'): 'MC',
    ('TipoViaCatastro', 'ML - MUELLE'): 'ML',
    ('TipoViaCatastro', 'MO - MONTE'): 'MO',
    ('TipoViaCatastro', 'PB - POBLADO'): 'PB',
    ('TipoViaCatastro', 'PC - PARTICULAR'): 'PC',
    ('TipoViaCatastro', 'PE - PARQUE'): 'PE',
    ('TipoViaCatastro', 'PO - POLIGONO'): 'PO',
    ('TipoViaCatastro', 'PJ - PARAJE'): 'PJ',
    ('TipoViaCatastro', 'PL - PLAZUELA'): 'PL',
    ('TipoViaCatastro', 'PR - PROLONGACION'): 'PR',
    ('TipoViaCatastro', 'PS - PASEO'): 'PS',
    ('TipoViaCatastro', 'PT - PUENTE'): 'PT',
    ('TipoViaCatastro', 'PZ - PLAZA'): 'PZ',
    ('TipoViaCatastro', 'RA - RAMAL'): 'RA',
    ('TipoViaCatastro', 'RO - RONDA'): 'RO',
    ('TipoViaCatastro', 'RR - RIBERA'): 'RR',
    ('TipoViaCatastro', 'SE - SENDERO'): 'SE',
    ('TipoViaCatastro', 'SU - SUBIDA'): 'SU',
    ('TipoViaCatastro', 'TR - TRAVESIA'): 'TR',
    ('TipoViaCatastro', 'UR - URBANIZACION'): 'UR',
    ('TipoViaCatastro', 'VC - VIADUCTO'): 'VC',
    ('TipoViaCatastro', 'VE - VEGA'): 'VE',
    ('GrupoFinalidad', 'A - Finalidad del Grupo A'): 'A',
    ('GrupoFinalidad', 'B - Finalidad del Grupo B'): 'B',
    ('GrupoFinalidad', 'C - Finalidad del Grupo C'): 'C',
    ('GrupoFinalidad', 'D - Finalidad del Grupo D'): 'D',
    ('GrupoFinalidad', 'E - Otras finalidades'): 'E',
    ('DisposicionObra', '1 - Cimentación y Estructura N/R'): 1,
    ('DisposicionObra', '2 - Estructrua Terminada'): 2,
    ('DisposicionObra', '3 - Albañilería y Cubiertas'): 3,
    ('DisposicionObra', '4 - Instalaciones y acabados'): 4,
    ('DisposicionObra', '5 - Terminaciones y C.F. Obra'): 5,
    ('DisposicionObra', '0 - (Sin descripción)'): 0,
    ('TipoGastoConstruccion', '1 - Demoliciones'): 1,
    ('TipoGastoConstruccion', '2 - Costes de urbanización'): 2,
    ('TipoGastoConstruccion', '4 - Costes construcción'): 4,
    ('TipoGastoConstruccion', '5 - Gastos construcción'): 5,
    ('TipoGastoConstruccion', '6 - Costes de comercialización'): 6,
    ('TipoGastoConstruccion', '7 - Costes financieros'): 7,
    ('TipoGastoConstruccion', '8 - Otros'): 8,
    ('TipoGastoConstruccion', '9 - GASTOS GENERALES'): 9,
    ('TipoGastoConstruccion', '21 - Custos Demolições'): 21,
    ('TipoGastoConstruccion', '22 - Custos de urbanização'): 22,
    ('TipoGastoConstruccion', '24 - Custos construção'): 24,
    ('TipoGastoConstruccion', '25 - Encargos construção'): 25,
    ('TipoGastoConstruccion', '26 - Encargos de comercialização'): 26,
    ('TipoGastoConstruccion', '28 - Outros'): 28,
    ('TipoGastoConstruccion', '29 - Diversos'): 29,
    ('TipoGastoConstruccion', '30 - Custos Diversos'): 30,
    ('TipoGastoConstruccion', '40 - Formalización suelo'): 40,
    ('TipoGastoConstruccion', '41 - Formalización obra nueva'): 41,
    ('TipoGastoConstruccion', '42 - Formalización D.H.'): 42,
    ('TipoGastoConstruccion', '43 - Formalización final de obra'): 43,
    ('TipoGastoConstruccion', '45 - Licencias y Tasas'): 45,
    ('TipoGastoConstruccion', '46 - Seguros e inspecciones'): 46,
    ('TipoGastoConstruccion', '47 - Proyecto de compensación'): 47,
    ('TipoGastoConstruccion', '48 - PAU'): 48,
    ('TipoGastoConstruccion', '49 - Plan Parcial'): 49,
    ('TipoGastoConstruccion', '50 - Plan Especial'): 50,
    ('TipoGastoConstruccion', '51 - Estudio de detalle'): 51,
    ('TipoGastoConstruccion', '52 - Proyecto de urbanización'): 52,
    ('TipoGastoConstruccion', '53 - Administración'): 53,
    ('TipoGastoConstruccion', '54 - Comercialización'): 54,
    ('TipoGastoConstruccion', '55 - Honorarios técnicos'): 55,
    ('TipoGastoConstruccion', '56 - Honorarios Dirección de Obra'): 56,
    ('TipoGastoConstruccion', '57 - Formalización'): 57,
    ('TipoGastoConstruccion', '58 - Proyectos edificación'): 58,
    ('TipoGastoConstruccion', '59 - Resto de gastos'): 59,
    ('TipoGastoConstruccion', '60 - Comercialización'): 60,
    ('TipoGastoConstruccion', '61 - Coste planeamiento y gestión'): 61,
    ('TipoGastoConstruccion', '62 - Proyecto de urbanización'): 62,
    ('TipoGastoConstruccion', '63 - Indemnizaciones'): 63,
    ('TipoGastoConstruccion', '64 - Demolic. vuelos incompatibles'): 64,
    ('TipoGastoConstruccion', '65 - Obras exter. y complementarias'): 65,
    ('TipoGastoConstruccion', '66 - Dir. facultativa obras urbaniz'): 66,
    ('TipoGastoConstruccion', '67 - Carga urbanística inscrita'): 67,
    ('TipoGastoConstruccion', '68 - Conservación'): 68,
    ('TipoGastoConstruccion', '69 - Costes de transformación'): 69,
    ('TipoGastoConstruccion', '70 - Planeamiento y gestión'): 70,
    ('TipoGastoConstruccion', '71 - Cargas y/o costes previos'): 71,
    ('TipoGastoConstruccion', '100 - Ingresos financieros'): 100,
    ('TipoGastoConstruccion', '72 - Comisión por estudio'): 72,
    ('TipoGastoConstruccion', '73 - Intereses del crédito'): 73,
    ('TipoValoracionRustica', '1 - Por rendimiento'): 1,
    ('TipoValoracionRustica', '2 - Total / Ha'): 2,
    ('TipoValoracionRustica', '3 - Total'): 3,
    ('CoeficienteHomogeneizacion', 'ALTURA - Altura'): 'ALTURA    ',
    ('CoeficienteHomogeneizacion', '53ANTIGUED - Antigüedad estimada'): '53ANTIGUED',
    ('CoeficienteHomogeneizacion', 'ASCENSOR - Ascensores'): 'ASCENSOR  ',
    ('CoeficienteHomogeneizacion', '53CALCON - Calidad de Construcción'): '53CALCON  ',
    ('CoeficienteHomogeneizacion', 'SUPER - Superficie'): 'SUPER     ',
    ('CoeficienteHomogeneizacion', 'EXTERIOR - Exterior'): 'EXTERIOR  ',
    ('CoeficienteHomogeneizacion', '53FACAMB - Factor ambiental'): '53FACAMB  ',
    ('CoeficienteHomogeneizacion', '53FACHADA - Fachada'): '53FACHADA ',
    ('CoeficienteHomogeneizacion', 'REGULAR - Planta Regular'): 'REGULAR   ',
    ('CoeficienteHomogeneizacion', 'ALT_LIB - Altura libre'): 'ALT_LIB   ',
    ('CoeficienteHomogeneizacion', '53USODES - Uso destino'): '53USODES  ',
    ('CoeficienteHomogeneizacion', '53ACCESIB - Accesibilidad'): '53ACCESIB ',
    ('CoeficienteHomogeneizacion', '53CLASCOM - Clasificación Comercial'): '53CLASCOM ',
    ('CoeficienteHomogeneizacion', '53VISIB - Visibilidad'): '53VISIB   ',
    ('CoeficienteHomogeneizacion', '53POLIV - Polivalencia'): '53POLIV   ',
    ('CoeficienteHomogeneizacion', 'TIP_OFE - Tipo de Oferta'): 'TIP_OFE   ',
    ('CoeficienteHomogeneizacion', 'SUP_PAR - Superficie de la Parcela'): 'SUP_PAR   ',
    ('CoeficienteHomogeneizacion', '53ACABADOS - Suma de acabados'): '53ACABADOS',
    ('CoeficienteHomogeneizacion', 'LUZ_MAX - Luz Máxima'): 'LUZ_MAX   ',
    ('CoeficienteHomogeneizacion', '53COMTER - Proximidad centros de comunicación de terrenos'): '53COMTER  ',
    ('CoeficienteHomogeneizacion', '53TIPENT - Tipo de entorno'): '53TIPENT  ',
    ('CoeficienteHomogeneizacion', '53INFRAES - Infraestructuras'): '53INFRAES ',
    ('CoeficienteHomogeneizacion', 'PARC_MIN - Parcela mínima'): 'PARC_MIN  ',
    ('CoeficienteHomogeneizacion', '53TOPOGRAF - Topografía'): '53TOPOGRAF',
    ('CoeficienteHomogeneizacion', '53MORFOLOG - Morfología'): '53MORFOLOG',
    ('CoeficienteHomogeneizacion', '(vacío) - Coeficiente de planta'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Superficie'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Antigüedad-Conservación'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Programa'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Ubicación'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Conservación'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Calidad'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Ascensor'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Rel. Sup CCC / Util'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Otros'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - Rel. Sup CCC / Sup. Parcela'): '          ',
    ('CoeficienteHomogeneizacion', '(vacío) - CTF'): '          ',
    ('TipoIncidencia', '01 - FALTA DOCUMENTACION LEGAL'): '01   ',
    ('TipoIncidencia', '02 - FALTA DOCUMENTACION GRÁFICA'): '02   ',
    ('TipoIncidencia', '03 - FALTA DOCUMENTACION URBANÍSTICA'): '03   ',
    ('TipoIncidencia', '04 - DEJADO MENSAJE EN CONTESTADOR'): '04   ',
    ('TipoIncidencia', '05 - DEJADO MENSAJE EN SUCURSAL'): '05   ',
    ('TipoIncidencia', '06 - DEJADO MENSAJE EN TELEFONO DE CONTACTO'): '06   ',
    ('TipoIncidencia', '07 - DIA DE VISITA POSTERGADO A SOLICITUD DE PERSONA DE CONTACTO'): '07   ',
    ('TipoIncidencia', '08 - IMPOSIBLE CONTACTO TELEFÓNICO'): '08   ',
    ('TipoIncidencia', '09 - PENDIENTE DE RECIBIR RESPUESTA'): '09   ',
    ('TipoIncidencia', '10 - NO CONTESTAN EN TELEFONO DE CONTACTO'): '10   ',
    ('TipoIncidencia', '11 - DAR DE ALTA CON FECHA'): '11   ',
    ('TipoIncidencia', '12 - ANULADA SEGUN SOLICITANTES'): '12   ',
    ('TipoIncidencia', '20 - NO REALIZABLE POR TASA'): '20   ',
    ('TipoIncidencia', '99 - OTROS'): '99   ',
    ('TerritorialBancaria', '1 - ANDALUCIA'): 1,
    ('TerritorialBancaria', '2 - ARAGON / NAVARRA / LA RIOJA'): 2,
    ('TerritorialBancaria', '3 - CANARIAS'): 3,
    ('TerritorialBancaria', '4 - CANTABRIA / ASTURIAS'): 4,
    ('TerritorialBancaria', '5 - CASTILLA LA MANCHA / EXTREMADURA'): 5,
    ('TerritorialBancaria', '6 - CASTILLA LEON'): 6,
    ('TerritorialBancaria', '7 - CATALUÑA'): 7,
    ('TerritorialBancaria', '8 - GALICIA'): 8,
    ('TerritorialBancaria', '9 - MADRID'): 9,
    ('TerritorialBancaria', '10 - PAIS VASCO'): 10,
    ('TerritorialBancaria', '11 - VALENCIA / MURCIA / BALEARES'): 11,
    ('TerritorialBancaria', '101 - ANDALUCIA'): 101,
    ('TerritorialBancaria', '102 - ARAGON / NAVARRA / LA RIOJA'): 102,
    ('TerritorialBancaria', '103 - CANARIAS'): 103,
    ('TerritorialBancaria', '104 - CANTABRIA / ASTURIAS'): 104,
    ('TerritorialBancaria', '105 - CASTILLA LA MANCHA / EXTREMADURA'): 105,
    ('TerritorialBancaria', '106 - CASTILLA LEON'): 106,
    ('TerritorialBancaria', '107 - CATALUÑA'): 107,
    ('TerritorialBancaria', '108 - GALICIA'): 108,
    ('TerritorialBancaria', '109 - MADRID'): 109,
    ('TerritorialBancaria', '110 - PAIS VASCO'): 110,
    ('TerritorialBancaria', '111 - VALENCIA / MURCIA / BALEARES'): 111,
    ('ZonaIaemi', '10801 - Periferia 1'): '10801',
    ('ZonaIaemi', '10802 - Periferia 2'): '10802',
    ('ZonaIaemi', '10803 - Periferia 3'): '10803',
    ('ZonaIaemi', '10811 - Negocios'): '10811',
    ('ZonaIaemi', '10812 - Nuevas áreas'): '10812',
    ('ZonaIaemi', '10813 - Resto'): '10813',
    ('ZonaIaemi', '12801 - Norte NACIONAL I, ctra COLMENAR'): '12801',
    ('ZonaIaemi', '12802 - Este NACIONAL II'): '12802',
    ('ZonaIaemi', '12803 - Oeste NACIONAL VI'): '12803',
    ('ZonaIaemi', '12804 - Sur NACIONALES III, IV y V'): '12804',
    ('ZonaIaemi', '12811 - Negocios'): '12811',
    ('ZonaIaemi', '12812 - Norte, desde PLAZA DE CASTILLA'): '12812',
    ('ZonaIaemi', '12813 - Este, desde M-30'): '12813',
    ('ZonaIaemi', '12814 - Centro'): '12814',
    ('ZonaIaemi', '12815 - Sur, desde ATOCHA, EMBAJADORES'): '12815',
    ('ZonaIaemi', '12816 - Oeste, desde M-30'): '12816',
    ('ZonaIaemi', '0 - Sin Zona'): '0    ',
    ('TipoUsoPartes', 'R - Residencial'): 'R',
    ('TipoUsoPartes', 'C - Comercial'): 'C',
    ('TipoUsoPartes', 'T - Terciario'): 'T',
    ('TipoUsoPartes', 'D - Dotacional'): 'D',
    ('TipoUsoPartes', 'I - Industrial'): 'I',
    ('TipoUsoPartes', 'A - Anexo'): 'A',
    ('TipoUsoEdificios', 'R - Residencial'): 'R',
    ('TipoUsoEdificios', 'C - Comercial'): 'C',
    ('TipoUsoEdificios', 'T - Terciario'): 'T',
    ('TipoUsoEdificios', 'D - Dotacional'): 'D',
    ('TipoUsoEdificios', 'I - Industrial'): 'I',
    ('TipoUsoEdificios', 'A - Anexo'): 'A',
    ('TipoUsoTerrenos', 'R - Residencial'): 'R',
    ('TipoUsoTerrenos', 'C - Comercial'): 'C',
    ('TipoUsoTerrenos', 'T - Terciario'): 'T',
    ('TipoUsoTerrenos', 'D - Dotacional'): 'D',
    ('TipoUsoTerrenos', 'I - Industrial'): 'I',
    ('TipoUsoTerrenos', 'A - Anexo'): 'A',
    ('TipoUsoFincasRusticas', 'F - Finca'): 'F',
    ('TipoUsoFincasRusticas', 'E - Regadios'): 'E',
    ('TipoUsoFincasRusticas', 'N - Secano'): 'N',
    ('TipoUsoFincasRusticas', 'L - Forestal'): 'L',
    ('TipoUsoFincasRusticas', 'P - Pastos'): 'P',
    ('TipoUsoFincasRusticas', 'K - Porcino'): 'K',
    ('TipoUsoFincasRusticas', 'S - Vacuno'): 'S',
    ('TipoUsoFincasRusticas', 'W - Caballar'): 'W',
    ('TipoUsoFincasRusticas', 'Z - Avicola'): 'Z',
    ('TipoUsoFincasRusticas', 'm - Labor secano'): 'm',
    ('TipoUsoFincasRusticas', 'b - Labor regadio'): 'b',
    ('TipoUsoFincasRusticas', 'g - Frutales de hueso'): 'g',
    ('TipoUsoFincasRusticas', 'Y - Frutales de pepita'): 'Y',
    ('TipoUsoFincasRusticas', 'y - Frutales de fruto seco'): 'y',
    ('TipoUsoFincasRusticas', 'j - Viñedo'): 'j',
    ('TipoUsoFincasRusticas', 'k - Olivar'): 'k',
    ('TipoUsoFincasRusticas', 'o - Huerta'): 'o',
    ('TipoUsoFincasRusticas', 'p - Cultivo bajo plástico'): 'p',
    ('TipoUsoFincasRusticas', 'q - Forrajeros'): 'q',
    ('TipoUsoFincasRusticas', 'Q - Improductivos'): 'Q',
    ('TipoUsoFincasRusticas', 's - Cultivos industriales'): 's',
    ('TipoUsoFincasRusticas', 'u - Cultivos intensivos'): 'u',
    ('TipoUsoFincasRusticas', 'U - Cultivos extensivos'): 'U',
    ('TipoUsoFincasRusticas', 'V - Exp. Ganadera intensiva'): 'V',
    ('TipoUsoFincasRusticas', 'v - Exp. Ganadera extensiva'): 'v',
    ('TipoUsoFincasRusticas', 'w - Varios aprovechamientos'): 'w',
    ('TipoUsoFincasRusticas', 'a - Uso agrícola'): 'a',
    ('TipoUsoFincasRusticas', 'c - Uso Ganadero'): 'c',
    ('TipoUsoFincasRusticas', 'd - Uso agroindustrial'): 'd',
    ('TipoUsoFincasRusticas', 'e - Por Superficie'): 'e',
    ('TipoUsoFincasRusticas', 'f - Partida Alzada'): 'f',
    ('TipoUsoOtrasTasaciones', 'M - Maquinaria'): 'M',
    ('TipoUsoOtrasTasaciones', 'B - Naves acuáticas'): 'B',
    ('TipoUsoOtrasTasaciones', 'V - Aeronaves'): 'V',
    ('TipoUsoOtrasTasaciones', 'G - Negocios'): 'G',
    ('TipoUsoOtrasTasaciones', 'Y - Activos Financieros'): 'Y',
    ('TipoUsoOtrasTasaciones', 'J - Artes y Joyas'): 'J',
    ('TipoUsoOtrasTasaciones', 'H - Semovivientes'): 'H',
    ('TipoUsoOtrasTasaciones', 'X - Propiedad intelectual'): 'X',
    ('TipoUsoOtrasTasaciones', 'U - Recursos naturales'): 'U',
    ('TipoUsoOtrasTasaciones', 'O - Otros'): 'O',
    ('DatosAuxAcristala', '01 - Luna Simple'): '01',
    ('DatosAuxAcristala', '02 - Climalit'): '02',
    ('DatosAuxAcristala', '03 - Securit'): '03',
    ('DatosAuxAcristala', '04 - Blindado'): '04',
    ('DatosAuxActividad', '01 - Restaurante'): '01',
    ('DatosAuxActividad', '02 - Panadería'): '02',
    ('DatosAuxActividad', '03 - Perfumería'): '03',
    ('DatosAuxActividad', '04 - Taller Mecánico'): '04',
    ('DatosAuxAireacond', '01 - No Tiene'): '01',
    ('DatosAuxAireacond', '02 - Individual'): '02',
    ('DatosAuxAireacond', '03 - Central'): '03',
    ('DatosAuxAparcexter', '01 - Parking'): '01',
    ('DatosAuxAparcexter', '02 - Superficie'): '02',
    ('DatosAuxAparcinter', '01 - Sotano'): '01',
    ('DatosAuxAparcinter', '02 - Superficie'): '02',
    ('DatosAuxAseos', '01 - No Tiene'): '01',
    ('DatosAuxAseos', '02 - Individuales'): '02',
    ('DatosAuxAseos', '03 - Comunitarios'): '03',
    ('DatosAuxCaldera', '01 - Central'): '01',
    ('DatosAuxCaldera', '02 - Individual'): '02',
    ('DatosAuxCaldera', '03 - No tiene'): '03',
    ('DatosAuxCalefaccio', '01 - No Tiene'): '01',
    ('DatosAuxCalefaccio', '02 - Individual'): '02',
    ('DatosAuxCalefaccio', '03 - Central'): '03',
    ('DatosAuxCarpexter', '02 - Metálica'): '02',
    ('DatosAuxCarpexter', '03 - Madera'): '03',
    ('DatosAuxCarpexter', '04 - Hierro'): '04',
    ('DatosAuxCarpexter', '04 - Aluminio'): '04',
    ('DatosAuxCarpexter', '04 - Aluminio Lacado'): '04',
    ('DatosAuxCarpexter', '04 - PVC'): '04',
    ('DatosAuxCarpinter', '02 - Metálica'): '02',
    ('DatosAuxCarpinter', '03 - Madera'): '03',
    ('DatosAuxCombustiaa', '01 - Electricidad'): '01',
    ('DatosAuxCombustiaa', '02 - Gas'): '02',
    ('DatosAuxCombustiaa', '03 - Gasoleo'): '03',
    ('DatosAuxCombustibl', '01 - Gas Natural'): '01',
    ('DatosAuxCombustibl', '02 - Gas Propano'): '02',
    ('DatosAuxCombustibl', '03 - Gas Butano'): '03',
    ('DatosAuxCombustibl', '04 - Gasoleo'): '04',
    ('DatosAuxCombustibl', '05 - Electricidad'): '05',
    ('DatosAuxCombustibl', '06 - Carbón'): '06',
    ('DatosAuxComunicaci', '01 - M-30'): '01',
    ('DatosAuxComunicaci', '02 - M-40'): '02',
    ('DatosAuxComunicaci', '03 - A-6'): '03',
    ('DatosAuxComunicaci', '04 - N-603'): '04',
    ('DatosAuxComunicaci', '05 - N-1'): '05',
    ('DatosAuxComunicaci', '06 - N-III'): '06',
    ('DatosAuxCubierta', '01 - Aliminio'): '01',
    ('DatosAuxCubierta', '02 - Pizarra'): '02',
    ('DatosAuxCubierta', '03 - Teja'): '03',
    ('DatosAuxCubierta', '04 - Terrazo'): '04',
    ('DatosAuxCubierta', '05 - Uralita'): '05',
    ('DatosAuxDatostelef', '01 - Teléfono'): '01',
    ('DatosAuxDestinoact', '01 - UNO'): '01',
    ('DatosAuxDestinoact', '02 - DOS'): '02',
    ('DatosAuxDestinoact', '03 - TRES'): '03',
    ('DatosAuxDisposicio', '01 - En línea'): '01',
    ('DatosAuxDisposicio', '02 - En batería'): '02',
    ('DatosAuxDistancias', '01 - 0-50 Metros.'): '01',
    ('DatosAuxDistancias', '02 - 50-100 Metros.'): '02',
    ('DatosAuxDistancias', '03 - 100-200 Metros'): '03',
    ('DatosAuxDistancias', '04 - Más de 200 Metros.'): '04',
    ('DatosAuxDistancias', '05 - Ni se sabe.'): '05',
    ('DatosAuxEmisoraa', '01 - Fan-Coil'): '01',
    ('DatosAuxEmisoraa', '02 - Conductores chapa'): '02',
    ('DatosAuxEmisoraa', '03 - Conductores fibra'): '03',
    ('DatosAuxEmisoraa', '04 - Consolas'): '04',
    ('DatosAuxEmisorcal', '01 - Chapa de Acero'): '01',
    ('DatosAuxEmisorcal', '02 - Aluminio Extruído'): '02',
    ('DatosAuxEmisorcal', '03 - Hierro fundido'): '03',
    ('DatosAuxEmplazamie', 'PK - PK.'): 'PK',
    ('DatosAuxEmplazamie', 'NR - Nº'): 'NR',
    ('DatosAuxEmplazamie', 'BL - Bloque'): 'BL',
    ('DatosAuxEmplazamie', 'PO - Portal'): 'PO',
    ('DatosAuxEmplazamie', 'ES - Escalera'): 'ES',
    ('DatosAuxEmplazamie', 'PL - Planta'): 'PL',
    ('DatosAuxEmplazamie', 'PI - Piso'): 'PI',
    ('DatosAuxEmplazamie', 'PT - Puerta'): 'PT',
    ('DatosAuxEmplazamie', 'PA - Parcela'): 'PA',
    ('DatosAuxEmplazamie', 'NA - Nave'): 'NA',
    ('DatosAuxEmplazamie', 'OF - Oficina'): 'OF',
    ('DatosAuxEmplazamie', 'VI - Vivienda'): 'VI',
    ('DatosAuxEmplazamie', 'LO - Local'): 'LO',
    ('DatosAuxEntidadfin', '01 - BBV'): '01',
    ('DatosAuxEntidadfin', '02 - Caja Madrid'): '02',
    ('DatosAuxEntidadfin', '03 - BSCH'): '03',
    ('DatosAuxEquipamien', '01 - Colegios'): '01',
    ('DatosAuxEquipamien', '02 - Parque'): '02',
    ('DatosAuxEquipamien', '03 - Zonas Comerciales'): '03',
    ('DatosAuxEquipamien', '04 - Zonas Deportivas'): '04',
    ('DatosAuxEquipamien', '05 - Centro Salud'): '05',
    ('DatosAuxEstadocon', '01 - Bueno'): '01',
    ('DatosAuxEstadocon', '02 - Malo'): '02',
    ('DatosAuxEstadocon', '03 - Regular'): '03',
    ('DatosAuxEstadocon', '04 - Reformado'): '04',
    ('DatosAuxEstadocon', '05 - Necesita Reforma'): '05',
    ('DatosAuxEstadoedi', '01 - Bueno'): '01',
    ('DatosAuxEstadoedi', '02 - Malo'): '02',
    ('DatosAuxEstadoedi', '03 - Regular'): '03',
    ('DatosAuxEstadoedi', '04 - Rehabilitado'): '04',
    ('DatosAuxEstadotrga', '01 - MAL'): '01',
    ('DatosAuxEstadotrga', '02 - BIEN'): '02',
    ('DatosAuxEstadotrga', '03 - REGULAR'): '03',
    ('DatosAuxEstadoviv', '01 - Vacía'): '01',
    ('DatosAuxEstadoviv', '02 - Amueblada'): '02',
    ('DatosAuxEstadoviv', '03 - Pdte. 1ª Ocupación'): '03',
    ('DatosAuxEstadoviv', '04 - Habitada Propiedad'): '04',
    ('DatosAuxEstadoviv', '05 - Necesita Reforma'): '05',
    ('DatosAuxEstancias', '01 - Salón'): '01',
    ('DatosAuxEstancias', '02 - Comedor'): '02',
    ('DatosAuxEstancias', '03 - Dormitorios'): '03',
    ('DatosAuxEstancias', '04 - Cocina'): '04',
    ('DatosAuxEstancias', '05 - Baños'): '05',
    ('DatosAuxEstancias', '06 - Aseo'): '06',
    ('DatosAuxEstancias', '07 - Pl. Baja'): '07',
    ('DatosAuxEstancias', '08 - Pl. Alta'): '08',
    ('DatosAuxEstancias', '09 - Pl. Semisótano'): '09',
    ('DatosAuxEstancias', '10 - Pl. Sótano'): '10',
    ('DatosAuxEstancias', '11 - Pl. Ático'): '11',
    ('DatosAuxEstructura', '01 - Hormigón Armado'): '01',
    ('DatosAuxEstructura', '02 - Madera'): '02',
    ('DatosAuxEstructura', '03 - Metálica'): '03',
    ('DatosAuxEstructura', '04 - Mixta'): '04',
    ('DatosAuxEstructura', '05 - Muros de Carga'): '05',
    ('DatosAuxFachadprin', '01 - Ladrillo Visto'): '01',
    ('DatosAuxFachadprin', '02 - Monocapa'): '02',
    ('DatosAuxFachadprin', '03 - Enfoscado'): '03',
    ('DatosAuxFachadprin', '04 - Piedra'): '04',
    ('DatosAuxFachadprin', '05 - Tirolesa'): '05',
    ('DatosAuxFachadprin', '06 - Madera'): '06',
    ('DatosAuxFachadprin', '07 - Metálica'): '07',
    ('DatosAuxFachadprin', '08 - Plástico'): '08',
    ('DatosAuxGasnatural', '01 - Gas Ciudad'): '01',
    ('DatosAuxGasnatural', '02 - Propano'): '02',
    ('DatosAuxInmobiliar', '01 - CISMISA'): '01',
    ('DatosAuxInstalext', '01 - Piscina'): '01',
    ('DatosAuxInstalext', '02 - Pista de Tenis'): '02',
    ('DatosAuxInstalext', '03 - Paddle'): '03',
    ('DatosAuxInstalext', '04 - Gimnasio'): '04',
    ('DatosAuxInstalext', '05 - Sauna'): '05',
    ('DatosAuxKwcontrata', '01 - 3,3 KW'): '01',
    ('DatosAuxKwcontrata', '02 - 4,4 KW'): '02',
    ('DatosAuxKwcontrata', '03 - 5,5 KW'): '03',
    ('DatosAuxKwcontrata', '04 - 6,6 KW'): '04',
    ('DatosAuxPavimentos', '01 - Gres'): '01',
    ('DatosAuxPavimentos', '02 - Mármol'): '02',
    ('DatosAuxPavimentos', '03 - Tarima'): '03',
    ('DatosAuxPavimentos', '04 - Terrazo'): '04',
    ('DatosAuxPavimentos', '05 - Baldosa'): '05',
    ('DatosAuxPavimentos', '06 - Loseta'): '06',
    ('DatosAuxPavimentos', '07 - Plaqueta'): '07',
    ('DatosAuxPavimentos', '08 - Ceramica'): '08',
    ('DatosAuxPlanta', '01 - 1ª'): '01',
    ('DatosAuxPlanta', '02 - 2ª'): '02',
    ('DatosAuxPlanta', '03 - 3ª'): '03',
    ('DatosAuxPosicion', '01 - Esquina'): '01',
    ('DatosAuxPosicion', '02 - Interior'): '02',
    ('DatosAuxPosicion', '03 - Frontal'): '03',
    ('DatosAuxPosicion', '04 - Trasero'): '04',
    ('DatosAuxPuertaent', '01 - Madera'): '01',
    ('DatosAuxPuertaent', '02 - Metálica'): '02',
    ('DatosAuxPuertaent', '03 - Blindada'): '03',
    ('DatosAuxSeguredi', '01 - Circuito Cerrado'): '01',
    ('DatosAuxSeguredi', '02 - Guardia Jurado'): '02',
    ('DatosAuxSegurinter', '02 - Alarma'): '02',
    ('DatosAuxSegurinter', '03 - Circuito Cerrado'): '03',
    ('DatosAuxSitiosinte', '01 - Museo del Prado'): '01',
    ('DatosAuxSitiosinte', '02 - Hipercor'): '02',
    ('DatosAuxSitiosinte', '03 - Gasolinera'): '03',
    ('DatosAuxSitiosinte', '04 - Retiro'): '04',
    ('DatosAuxSitiosinte', '05 - Casa de Campo'): '05',
    ('DatosAuxSoctasacio', '01 - Tasamadrid'): '01',
    ('DatosAuxSoctasacio', '02 - Tinsa'): '02',
    ('DatosAuxSoctasacio', '03 - UniTasa'): '03',
    ('DatosAuxSoctasacio', '04 - Entasa'): '04',
    ('DatosAuxTelefono', '02 - Público'): '02',
    ('DatosAuxTelefono', '03 - Privado'): '03',
    ('DatosAuxTipinstala', '01 - Agua Caliente'): '01',
    ('DatosAuxTipinstala', '02 - Calefacción'): '02',
    ('DatosAuxTipinstala', '03 - Aire Acondicionado'): '03',
    ('DatosAuxTipmanzana', '01 - Abierta'): '01',
    ('DatosAuxTipmanzana', '02 - Cerrada'): '02',
    ('DatosAuxTipoaltura', '01 - Piso(2º al penúltimo)'): '01',
    ('DatosAuxTipoaltura', '02 - Sótano'): '02',
    ('DatosAuxTipoaltura', '03 - Semisótano'): '03',
    ('DatosAuxTipoaltura', '04 - Bajo'): '04',
    ('DatosAuxTipoaltura', '05 - Primero'): '05',
    ('DatosAuxTipoaltura', '06 - Entreplanta'): '06',
    ('DatosAuxTipoaltura', '07 - Principal'): '07',
    ('DatosAuxTipoaltura', '08 - Último'): '08',
    ('DatosAuxTipoedifi', '01 - Vivienda'): '01',
    ('DatosAuxTipoedifi', '02 - Local Comercial'): '02',
    ('DatosAuxTipoedifi', '03 - Edificio Independiente'): '03',
    ('DatosAuxTipoedifi', '04 - Edificio de Oficinas'): '04',
    ('DatosAuxTipoficina', '01 - Tipo 1'): '01',
    ('DatosAuxTipoficina', '02 - Tipo 2'): '02',
    ('DatosAuxTipoficina', '03 - Tipo 3'): '03',
    ('DatosAuxTipoplaza', '01 - Simple'): '01',
    ('DatosAuxTipoplaza', '02 - Doble'): '02',
    ('DatosAuxTipportal', '01 - Gres'): '01',
    ('DatosAuxTipportal', '02 - Madera'): '02',
    ('DatosAuxTipportal', '03 - Marmol'): '03',
    ('DatosAuxTipportal', '04 - Terrazo'): '04',
    ('DatosAuxTipportero', '01 - No Tiene'): '01',
    ('DatosAuxTipportero', '02 - Físico'): '02',
    ('DatosAuxTipportero', '03 - Automático'): '03',
    ('DatosAuxTipportero', '04 - Ambos'): '04',
    ('DatosAuxTransporte', '01 - Autobuses.'): '01',
    ('DatosAuxTransporte', '02 - Metro'): '02',
    ('DatosAuxTransporte', '03 - FF.CC.'): '03',
    ('DatosAuxTransporte', '04 - Aeropuerto'): '04',
    ('DatosAuxTransporte', '05 - Puerto'): '05',
    ('DatosAuxTransporte', '06 - Hospital'): '06',
    ('DatosAuxTransporte', '07 - Estadio'): '07',
    ('DatosAuxUsos', '01 - Residencial'): '01',
    ('DatosAuxUsos', '02 - Terciario'): '02',
    ('DatosAuxUsos', '03 - Industrial'): '03',
    ('DatosAuxUsos', '04 - Dotacional'): '04',
    ('DatosAuxUsos', '05 - Comercial'): '05',
    ('DatosAuxVentilacio', '01 - Forzada'): '01',
    ('DatosAuxVentilacio', '02 - Natural'): '02',
    ('AuxTriaNivelYEntorno', '1 - Alto (Nivel socio-económico Zona)'): '1',
    ('AuxTriaNivelYEntorno', '2 - Medio Alto (Nivel socio-económico Zona)'): '2',
    ('AuxTriaNivelYEntorno', '3 - Medio (Nivel socio-económico Zona)'): '3',
    ('AuxTriaNivelYEntorno', '4 - Medio Bajo (Nivel socio-económico Zona)'): '4',
    ('AuxTriaNivelYEntorno', '5 - Bajo (Nivel socio-económico Zona)'): '5',
    ('AuxTriaNivelYEntorno', '1 - > 3.000 (Superficie Parcela (m2))'): '1',
    ('AuxTriaNivelYEntorno', '2 - 1.601-3.000 (Superficie Parcela (m2))'): '2',
    ('AuxTriaNivelYEntorno', '3 - 601-1.600 (Superficie Parcela (m2))'): '3',
    ('AuxTriaNivelYEntorno', '4 - 250-600 (Superficie Parcela (m2))'): '4',
    ('AuxTriaNivelYEntorno', '5 - < 250 (Superficie Parcela (m2))'): '5',
    ('AuxTriaNivelYEntorno', '1 - <= 65 (Superficie Local (m2))'): '1',
    ('AuxTriaNivelYEntorno', '2 - 66-100 (Superficie Local (m2))'): '2',
    ('AuxTriaNivelYEntorno', '3 - 101-150 (Superficie Local (m2))'): '3',
    ('AuxTriaNivelYEntorno', '4 - 151-200 (Superficie Local (m2))'): '4',
    ('AuxTriaNivelYEntorno', '5 - > 200 (Superficie Local (m2))'): '5',
    ('AuxTriaNivelYEntorno', '1 - Inmediato (Cercanía vías rápidas)'): '1',
    ('AuxTriaNivelYEntorno', '2 - Próximo (Cercanía vías rápidas)'): '2',
    ('AuxTriaNivelYEntorno', '3 - Lejano (Cercanía vías rápidas)'): '3',
    ('AuxTriaNivelYEntorno', '1 - EE en CN (Tipo Edificio y Tipo Zona)'): '1',
    ('AuxTriaNivelYEntorno', '2 - EM en CN (Tipo Edificio y Tipo Zona)'): '2',
    ('AuxTriaNivelYEntorno', '3 - EE cerca CN (Tipo Edificio y Tipo Zona)'): '3',
    ('AuxTriaNivelYEntorno', '4 - EM cerca CN (Tipo Edificio y Tipo Zona)'): '4',
    ('AuxTriaNivelYEntorno', '5 - Lejos CN (Tipo Edificio y Tipo Zona)'): '5',
    ('AuxTriaSituacionYTipo', '1 - Buena (Situación dentro de zona)'): '1',
    ('AuxTriaSituacionYTipo', '2 - Neutra (Situación dentro de zona)'): '2',
    ('AuxTriaSituacionYTipo', '3 - Mala (Situación dentro de zona)'): '3',
    ('AuxTriaSituacionYTipo', '1 - Aislada (Tipo)'): '1',
    ('AuxTriaSituacionYTipo', '2 - Pareada (Tipo)'): '2',
    ('AuxTriaSituacionYTipo', '3 - Adosada (Tipo)'): '3',
    ('AuxTriaSituacionYTipo', '1 - Bueno (Interés Comercial Zona)'): '1',
    ('AuxTriaSituacionYTipo', '2 - Neutro (Interés Comercial Zona)'): '2',
    ('AuxTriaSituacionYTipo', '3 - Malo (Interés Comercial Zona)'): '3',
    ('AuxTriaCalidadYFachada', '1 - Alta (Calidad Construcción)'): '1',
    ('AuxTriaCalidadYFachada', '2 - Media (Calidad Construcción)'): '2',
    ('AuxTriaCalidadYFachada', '3 - Baja (Calidad Construcción)'): '3',
    ('AuxTriaCalidadYFachada', '1 - > 10 (Longitud fachada (m))'): '1',
    ('AuxTriaCalidadYFachada', '2 - 3-10 (Longitud fachada (m))'): '2',
    ('AuxTriaCalidadYFachada', '3 - < 3 (Longitud fachada (m))'): '3',
    ('TipoInmuebleBE2014', '110 - Terrenos distintos del nivel urbanístico I'): '110  ',
    ('TipoInmuebleBE2014', '111 - Terrenos de nivel urbanístico I'): '111  ',
    ('TipoInmuebleBE2014', '112 - Fincas rústicas'): '112  ',
    ('TipoInmuebleBE2014', '120 - Edificios en Proyecto Obra Nueva'): '120  ',
    ('TipoInmuebleBE2014', '121 - Edificios en Proyecto de rehabilitación'): '121  ',
    ('TipoInmuebleBE2014', '131 - Edificios y elementos en construcción o rehabilitación de uso residencial 1ª residencia'): '131  ',
    ('TipoInmuebleBE2014', '132 - Edificios y elementos en construcción o rehabilitación de uso residencial 2ª residencia'): '132  ',
    ('TipoInmuebleBE2014', '133 - Edificios y elementos en construcción o rehabilitación de oficinas'): '133  ',
    ('TipoInmuebleBE2014', '134 - Edificios y elementos en construcción o rehabilitación de uso comercial'): '134  ',
    ('TipoInmuebleBE2014', '135 - Edificios y elementos en construcción o rehabilitación Industriales'): '135  ',
    ('TipoInmuebleBE2014', '136 - Edificios y elementos en construcción o rehabilitación Otros Edificios'): '136  ',
    ('TipoInmuebleBE2014', '141 - Edificios terminados de uso residencial de 1ª residencia'): '141  ',
    ('TipoInmuebleBE2014', '142 - Edificios terminados de uso residencial de 2ª residencia'): '142  ',
    ('TipoInmuebleBE2014', '143 - Edificios terminados de oficinas'): '143  ',
    ('TipoInmuebleBE2014', '144 - Edificios terminados de uso comercial'): '144  ',
    ('TipoInmuebleBE2014', '145 - Edificios terminados de Industriales'): '145  ',
    ('TipoInmuebleBE2014', '146 - Edificios terminados Otros Edificios'): '146  ',
    ('TipoInmuebleBE2014', '151 - Elementos Terminado Viviendas situadas en edificios o bloques'): '151  ',
    ('TipoInmuebleBE2014', '152 - Elementos Terminado Viviendas unifamiliares'): '152  ',
    ('TipoInmuebleBE2014', '153 - Elementos Terminado Oficinas (Elementos de edificios)'): '153  ',
    ('TipoInmuebleBE2014', '154 - Elementos Terminado Locales comerciales (Elementos de edificios)'): '154  ',
    ('TipoInmuebleBE2014', '155 - Elementos Terminado Otros elementos de edificios'): '155  ',
    ('TipoInmuebleBE2014', '161 - Inmuebles ligados a una explotación económica en construcción o rehabilitación'): '161  ',
    ('TipoInmuebleBE2014', '162 - Inmuebles ligados a una explotación económica terminados'): '162  ',
    ('TipoInmuebleBE2014', '17 - Otras Edificaciones'): '17   ',
    ('TipoInmuebleBE2014', '21 - Maquinaria, instalaciones y otros bienes muebles corporales'): '21   ',
    ('TipoInmuebleBE2014', '22 - Empresas'): '22   ',
    ('TipoInmuebleBE2014', '23 - Fondos de comercio, activos inmateriales, opciones, derechos y otros'): '23   ',
    ('TipoInmuebleBE2014', 'PRO1 - Patrimonios'): 'PRO1 ',
    ('SituacionPlaneamiento', 'PLNAD - Plan general. Aprobado definitivamente'): 'PLNAD',
    ('SituacionPlaneamiento', 'PLNNA - Plan general. Ninguna aprobación'): 'PLNNA',
    ('SituacionPlaneamiento', 'PLNAI - Plan general. Aprobado inicialmente'): 'PLNAI',
    ('SituacionPlaneamiento', 'PLNAP - Plan general. Aprobado provisionalmente'): 'PLNAP',
    ('SituacionPlaneamiento', 'NORAD - Normas Subsidiarias. Aprobado definitivamente'): 'NORAD',
    ('SituacionPlaneamiento', 'NORNA - Normas Subsidiarias. Ninguna aprobación'): 'NORNA',
    ('SituacionPlaneamiento', 'NORAI - Normas Subsidiarias. Aprobado inicialmente'): 'NORAI',
    ('SituacionPlaneamiento', 'NORAP - Normas Subsidiarias. Aprobado provisionalmente'): 'NORAP',
    ('SituacionPlaneamiento', 'DELAD - Delimitación del casco urbano. Aprobado definitivamente'): 'DELAD',
    ('SituacionPlaneamiento', 'DELNA - Delimitación del casco urbano. Ninguna aprobación'): 'DELNA',
    ('SituacionPlaneamiento', 'DELAI - Delimitación del casco urbano. Aprobado inicialmente'): 'DELAI',
    ('SituacionPlaneamiento', 'DELAP - Delimitación del casco urbano. Aprobado provisionalmente'): 'DELAP',
    ('SituacionPlaneamiento', 'OTRAD - Otro. Aprobado definitivamente'): 'OTRAD',
    ('SituacionPlaneamiento', 'OTRNA - Otro. Ninguna aprobación'): 'OTRNA',
    ('SituacionPlaneamiento', 'OTRAI - Otro. Aprobado inicialmente'): 'OTRAI',
    ('SituacionPlaneamiento', 'OTRAP - Otro. Aprobado provisionalmente'): 'OTRAP',
    ('FinalidadBE', '1.1 - Constituir garantía hipotecaria de préstamos sujetos a la Ley 2/1981'): '1.1  ',
    ('FinalidadBE', '1.2 - Constituir garantía hipotecaria de los restantes préstamos'): '1.2  ',
    ('FinalidadBE', '2 - Requeridos por las normas contables que rigen las entidades de crédito'): '2    ',
    ('FinalidadBE', '3 - Inmovilizado de cobertura de las provisiones técnicas de las entidades aseguradoras'): '3    ',
    ('FinalidadBE', '4 - Patrimonio de instituciones de inversión colectiva inmobiliarias'): '4    ',
    ('FinalidadBE', '5 - Patrimonio de fondos de pensiones'): '5    ',
    ('FinalidadBE', '6 - Otras valoraciones a efectos mercantiles o contables'): '6    ',
    ('FinalidadBE', '7 - Adquisición o venta'): '7    ',
    ('FinalidadBE', '8 - Expropiaciones'): '8    ',
    ('FinalidadBE', '9 - Otras finalidades'): '9    ',
    ('FinalidadBE', '2.2 - Circular 4/2017. Análisis y cobertura riesgo de crédito'): '2.2  ',
    ('FinalidadBE', '2.3 - Circular 4/2017. Valor de Mercado para Adjudicados'): '2.3  ',
    ('DocumentacionRegistral', 'SISUF - SI. Suficiente.'): 'SISUF',
    ('DocumentacionRegistral', 'SIINS - SI. Insuficiente.'): 'SIINS',
    ('DocumentacionRegistral', 'SIPRE - SI. Prescrita'): 'SIPRE',
    ('DocumentacionRegistral', 'SIEXP - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. > de 4 años sin expediente sancionador'): 'SIEXP',
    ('DocumentacionRegistral', 'SILEG - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. < de 4 años y legalizable'): 'SILEG',
    ('DocumentacionRegistral', 'SINOL - SI. Pero sin D.O.N. o ésta no está inscrita. Terminada. < de 4 años y no legalizable'): 'SINOL',
    ('DocumentacionRegistral', 'SINOT - SI. Pero sin D.O.N. o ésta no está inscrita. No Terminada'): 'SINOT',
    ('DocumentacionRegistral', 'SIPET - SI. Pendiente inscripción. Todo el inmueble'): 'SIPET',
    ('DocumentacionRegistral', 'SIPES - SI. Pendiente inscripción. Segregación'): 'SIPES',
    ('DocumentacionRegistral', 'SIPEA - SI. Pendiente inscripción. Segregación y agrupación'): 'SIPEA',
    ('DocumentacionRegistral', 'NOSED - No se dispone'): 'NOSED',
    ('TipoSueloUrbanistico', 'URBAN - Urbano'): 'URBAN',
    ('TipoSueloUrbanistico', 'URBLE - Urbanizable'): 'URBLE',
    ('TipoSueloUrbanistico', 'NOURB - No urbanizable'): 'NOURB',
    ('ClasificacionSueloDetalle', 'URBAC - Suelo Urbano Consolidado'): 'URBAC',
    ('ClasificacionSueloDetalle', 'URBNC - Suelo Urbano No Consolidado'): 'URBNC',
    ('ClasificacionSueloDetalle', 'URDEL - Suelo Urbanizable Delimitado'): 'URDEL',
    ('ClasificacionSueloDetalle', 'URNDE - Suelo Urbanizable No Delimitado'): 'URNDE',
    ('ClasificacionSueloDetalle', 'UZABL - Suelo No Urbanizable'): 'UZABL',
    ('ClasificacionSueloDetalle', 'OTROS - Ver observaciones'): 'OTROS',
    ('ComprobacionAfeccionUrbanistica', 'SIUSI - SI. No sujeto a afección urbanística'): 'SIUSI',
    ('ComprobacionAfeccionUrbanistica', 'SIUSA - SI. Sujeto a afección urbanística'): 'SIUSA',
    ('ComprobacionAfeccionUrbanistica', 'SIUNO - NO'): 'SIUNO',
    ('EstadoUrbanizacion', 'EURSI - Si, completamente'): 'EURSI',
    ('EstadoUrbanizacion', 'EURNO - No, sin urbanizar'): 'EURNO',
    ('EstadoUrbanizacion', 'EURNC - No completamente pero zona consolidada.'): 'EURNC',
    ('EstadoUrbanizacion', 'EUREJ - En fase de urbanización o ejecutándose o en proyecto.'): 'EUREJ',
    ('EstadoGestionUrbanistica', 'SIUTG - Totalmente gestionado.'): 'SIUTG',
    ('EstadoGestionUrbanistica', 'SIUSC - Pendiente de gestión a desarrollar mediante el sistema de Compensación'): 'SIUSC',
    ('EstadoGestionUrbanistica', 'SIUCS - Pendiente de gestión a desarrollar mediante el sistema de Cooperacion'): 'SIUCS',
    ('EstadoGestionUrbanistica', 'SIUSE - Pendiente de gestión a desarrollar mediante el sistema de Expropiación'): 'SIUSE',
    ('EstadoGestionUrbanistica', 'SIUSO - Pendiente de gestión a desarrollar mediante el sistema de Otros'): 'SIUSO',
    ('TipoGestionUrbanistica', 'PRIVA - Gestión privada'): 'PRIVA',
    ('TipoGestionUrbanistica', 'PUBLI - Gestión pública'): 'PUBLI',
    ('TipoGestionUrbanistica', 'MIXTA - Gestión mixta privada y pública'): 'MIXTA',
    ('TipoGestionUrbanistica', 'OTROS - Otros'): 'OTROS',
    ('AdecuacionOrdenacionUrbanistica', 'PARSO - SI'): 'PARSO',
    ('AdecuacionOrdenacionUrbanistica', 'PARNO - NO. Exceso superficie (Controlar Identificación Físico-Registral)'): 'PARNO',
    ('AdecuacionOrdenacionUrbanistica', 'PARNF - NO. Fuera de ordenación'): 'PARNF',
    ('AdecuacionOrdenacionUrbanistica', 'PAFEX - Sujeto a expropiación'): 'PAFEX',
    ('AdecuacionOrdenacionUrbanistica', 'PARNC - Dato no constatado'): 'PARNC',
    ('AdecuacionOrdenacionUrbanistica', 'PAROT - Otra casuística'): 'PAROT',
    ('AdecuacionUsosUrbanisticos', 'PAUSI - SI'): 'PAUSI',
    ('AdecuacionUsosUrbanisticos', 'PAUS1 - SI. Sin licencia 1ª ocupación (Sólo antigüedad = 0)'): 'PAUS1',
    ('AdecuacionUsosUrbanisticos', 'PAUNO - NO'): 'PAUNO',
    ('AdecuacionUsosUrbanisticos', 'PAUNC - NO. Con licencia funcionamiento (solo ILAE)'): 'PAUNC',
    ('AdecuacionUsosUrbanisticos', 'PAUNS - NO. Sin licencia funcionamiento (solo ILAE locales comerciales e industriales)'): 'PAUNS',
    ('AdecuacionUsosUrbanisticos', 'PAUNC - Dato no constatado'): 'PAUNC',
    ('AdecuacionUsosUrbanisticos', 'PAUOT - Otra casuística'): 'PAUOT',
    ('ProteccionUrbanistica', 'PURSI - SI'): 'PURSI',
    ('ProteccionUrbanistica', 'PURNC - Dato no constatado'): 'PURNC',
    ('ProteccionUrbanistica', 'PURNO - NO'): 'PURNO',
    ('UsoSueloNoUrbanizable', 'SIUDH - Destinados explotación agropecuaria (fincas rústicas)'): 'SIUDH',
    ('UsoSueloNoUrbanizable', 'SIUOS - No susceptibles de explotación agropecuaria'): 'SIUOS',
    ('ConstruidoNormativaAnterior', 'SI - El inmueble se construyó de acuerdo con una normativa anterior a la vigente.'): 'SI   ',
    ('ConstruidoNormativaAnterior', 'DESCO - Se desconoce si el inmueble fue construido de acuerdo con una normativa anterior a la vigente.'): 'DESCO',
    ('SituacionFueraOrdenacion', 'SI - El inmueble está fuera de ordenación.'): 'SI   ',
    ('SituacionFueraOrdenacion', 'NO - No.'): 'NO   ',
    ('DisconformidadUsos', 'SI - El inmueble está en situación de uso disconforme. Se considera que la no adecuación descrita no incide sobre el valor de tasación adoptado.'): 'SI   ',
    ('DisconformidadUsos', 'NO - No.'): 'NO   ',
    ('DisconformidadVolumen', 'SI - El inmueble está en situación de volumen disconforme. Se considera que la no adecuación descrita no incide sobre el valor de tasación adoptado.'): 'SI   ',
    ('DisconformidadVolumen', 'NO - No.'): 'NO   ',
    ('PlaneamientoEstudioDetalle', 'SIUAQ - No necesario'): 'SIUAQ',
    ('PlaneamientoEstudioDetalle', 'SIUAW - Necesario. Sin redactar'): 'SIUAW',
    ('PlaneamientoEstudioDetalle', 'SIUWS - Necesario. Redactado'): 'SIUWS',
    ('PlaneamientoEstudioDetalle', 'SIUOJ - Necesario. Aprobación Inicial'): 'SIUOJ',
    ('PlaneamientoEstudioDetalle', 'SIULL - Necesario. Aprobación Provisional'): 'SIULL',
    ('PlaneamientoEstudioDetalle', 'SIUOP - Necesario. Aprobación Definitiva'): 'SIUOP',
    ('PlaneamientoPAU', 'SIUJX - No necesario'): 'SIUJX',
    ('PlaneamientoPAU', 'SIUHZ - Necesario. Sin redactar'): 'SIUHZ',
    ('PlaneamientoPAU', 'SIUZH - Necesario. Redactado'): 'SIUZH',
    ('PlaneamientoPAU', 'SIUJC - Necesario. Aprobación Inicial'): 'SIUJC',
    ('PlaneamientoPAU', 'SIUCJ - Necesario. Aprobación Provisional'): 'SIUCJ',
    ('PlaneamientoPAU', 'SIUOQ - Necesario. Aprobación Definitiva'): 'SIUOQ',
    ('PlaneamientoCompensacion', 'SIUYY - No necesario'): 'SIUYY',
    ('PlaneamientoCompensacion', 'SIUHH - Necesario. Sin redactar'): 'SIUHH',
    ('PlaneamientoCompensacion', 'SIUWQ - Necesario. Redactado'): 'SIUWQ',
    ('PlaneamientoCompensacion', 'SIUVV - Necesario. Aprobación Inicial'): 'SIUVV',
    ('PlaneamientoCompensacion', 'SIUXZ - Necesario. Aprobación Provisional'): 'SIUXZ',
    ('PlaneamientoCompensacion', 'SIUJJ - Necesario. Aprobación Definitiva'): 'SIUJJ',
    ('PlaneamientoPERI', 'SIUNN - No necesario'): 'SIUNN',
    ('PlaneamientoPERI', 'SIUED - Necesario. Sin redactar'): 'SIUED',
    ('PlaneamientoPERI', 'SIUSV - Necesario. Redactado'): 'SIUSV',
    ('PlaneamientoPERI', 'SIUXX - Necesario. Aprobación Inicial'): 'SIUXX',
    ('PlaneamientoPERI', 'SIUZZ - Necesario. Aprobación Provisional'): 'SIUZZ',
    ('PlaneamientoPERI', 'SIUMA - Necesario. Aprobación Definitiva'): 'SIUMA',
    ('PlaneamientoPlanParcial', 'SIUQO - No necesario'): 'SIUQO',
    ('PlaneamientoPlanParcial', 'SIUPQ - Necesario. Sin redactar'): 'SIUPQ',
    ('PlaneamientoPlanParcial', 'SIUQP - Necesario. Redactado'): 'SIUQP',
    ('PlaneamientoPlanParcial', 'SIUEW - Necesario. Aprobación Inicial'): 'SIUEW',
    ('PlaneamientoPlanParcial', 'SIUWE - Necesario. Aprobación Provisional'): 'SIUWE',
    ('PlaneamientoPlanParcial', 'SIUHD - Necesario. Aprobación Definitiva'): 'SIUHD',
    ('PlaneamientoUrbanizacion', 'SIUGA - No necesario'): 'SIUGA',
    ('PlaneamientoUrbanizacion', 'SIUHB - Necesario. Sin redactar'): 'SIUHB',
    ('PlaneamientoUrbanizacion', 'SIUBH - Necesario. Redactado'): 'SIUBH',
    ('PlaneamientoUrbanizacion', 'SIUMZ - Necesario. Aprobación Inicial'): 'SIUMZ',
    ('PlaneamientoUrbanizacion', 'SIUZM - Necesario. Aprobación Provisional'): 'SIUZM',
    ('PlaneamientoUrbanizacion', 'SIUNZ - Necesario. Aprobación Definitiva'): 'SIUNZ',
    ('PlaneamientoOtrosInstrumentos', 'SIUZN - No necesario'): 'SIUZN',
    ('PlaneamientoOtrosInstrumentos', 'SIUKA - Necesario. Sin redactar'): 'SIUKA',
    ('PlaneamientoOtrosInstrumentos', 'SIUAK - Necesario. Redactado'): 'SIUAK',
    ('PlaneamientoOtrosInstrumentos', 'SIUKQ - Necesario. Aprobación Inicial'): 'SIUKQ',
    ('PlaneamientoOtrosInstrumentos', 'SIUQK - Necesario. Aprobación Provisional'): 'SIUQK',
    ('PlaneamientoOtrosInstrumentos', 'SIUXJ - Necesario. Aprobación Definitiva'): 'SIUXJ',
    ('RegimenProteccionPublica', 'NO - NO.'): 'NO   ',
    ('RegimenProteccionPublica', 'SIVPE - SI. Limitado precio de venta. VPP E (Vivienda protegida de Régimen especial)'): 'SIVPE',
    ('RegimenProteccionPublica', 'SIVPG - SI. Limitado precio de venta. VPP G (Vivienda protegida de Régimen General)'): 'SIVPG',
    ('RegimenProteccionPublica', 'SIVPT - SI. Limitado precio de venta. VPT (Vivienda protegida de Precio Concertado)'): 'SIVPT',
    ('RegimenProteccionPublica', 'SIVPO - SI. Limitado precio de venta. Adquisición de viviendas existentes o usadas (VPO régimen estatal del 78 construidas como libres que posteriormente solicitan la calificación)'): 'SIVPO',
    ('RegimenProteccionPublica', 'SINOL - SI. No vigente o no limitado precio de venta.'): 'SINOL',
    ('RegimenProteccionPublica', 'IMPDE - Dato Impreciso. VPO régimen desconocido.'): 'IMPDE',
    ('RegimenProteccionPublica', 'IMPSO - Dato Impreciso. Se sospecha es VPO.'): 'IMPSO',
    ('TipoTasacionBE2014', '111 - Tasación Completa (Metodología ECO - Finalidad A - Con visita interior)'): '111  ',
    ('TipoTasacionBE2014', '112 - Tasación Completa (Metodología ECO - Finalidad BCD)'): '112  ',
    ('TipoTasacionBE2014', '113 - Tasación Completa (Metodología ECO - Finalidad A - Sin visita interior)'): '113  ',
    ('TipoTasacionBE2014', '120 - Tasación Completa (Otras Metodologías)'): '120  ',
    ('TipoTasacionBE2014', '200 - Modelos Automáticos de Valoración (AVM)'): '200  ',
    ('TipoTasacionBE2014', '300 - Internet'): '300  ',
    ('TipoTasacionBE2014', '400 - Actualización de Tasaciones'): '400  ',
    ('TipoTasacionBE2014', '500 - Valoración Intermedia de Obra (VIO)'): '500  ',
    ('TipoTasacionBE2014', '600 - Resto'): '600  ',
    ('MetodoValoracionBE', 'C - Coste'): 'C    ',
    ('MetodoValoracionBE', 'M - Comparación'): 'M    ',
    ('MetodoValoracionBE', 'V - Valor Máximo Legal'): 'V    ',
    ('MetodoValoracionBE', 'RN - Actualización de Rentas con contrato sin mercado de Alquiler'): 'RN   ',
    ('MetodoValoracionBE', 'MA - Actualización de Rentas. Ac. Mercado Alquiler'): 'MA   ',
    ('MetodoValoracionBE', 'RE - Actualización de Rentas. Ac. Explotación Económica'): 'RE   ',
    ('MetodoValoracionBE', 'OM - Otros'): 'OM   ',
    ('MetodoValoracionBE', 'SE - Residual Estático'): 'SE   ',
    ('MetodoValoracionBE', 'SD - Residual Dinámico'): 'SD   ',
    ('MetodoValoracionBE', 'DE - Derecho Real'): 'DE   ',
    ('TipoClienteBE2014', '1 - Bancos'): '1    ',
    ('TipoClienteBE2014', '2 - Cajas de ahorro'): '2    ',
    ('TipoClienteBE2014', '3 - Cooperativas de crédito'): '3    ',
    ('TipoClienteBE2014', '4 - Establecimientos financieros de crédito y sociedades de garantía recíproca'): '4    ',
    ('TipoClienteBE2014', '5 - Entidades aseguradoras'): '5    ',
    ('TipoClienteBE2014', '6 - Administraciones y organismos públicos'): '6    ',
    ('TipoClienteBE2014', '7 - Instituciones de inversión colectiva inmobiliaria'): '7    ',
    ('TipoClienteBE2014', '8 - Fondos de pensiones'): '8    ',
    ('TipoClienteBE2014', '9 - Sociedades de gestión de activos'): '9    ',
    ('TipoClienteBE2014', '10 - Otras personas jurídicas'): '10   ',
    ('TipoClienteBE2014', '11 - Personas física'): '11   ',
    ('OtrosBienesTasadosBE', '(vacío) - No procede'): '     ',
    ('OtrosBienesTasadosBE', 'OBINM - Otros bienes inmuebles'): 'OBINM',
    ('OtrosBienesTasadosBE', 'MAQUI - Maquinaria, instalaciones y otros bienes muebles corporales'): 'MAQUI',
    ('OtrosBienesTasadosBE', 'EMPRE - Empresas'): 'EMPRE',
    ('OtrosBienesTasadosBE', 'FONDO - Fondos de comercio, activos inmateriales, opciones, derechos y otros'): 'FONDO',
    ('OtrosBienesTasadosBE', 'PATRI - Patrimonios'): 'PATRI',
    ('CautelaCondicionanteAEV', 'ID - Cautela derivada de un problema relativo a la identificación del inmueble.'): 'ID   ',
    ('CautelaCondicionanteAEV', 'CP - Cautela derivada de la imposibilidad de llevar a cabo alguna comprobación ligada a la inspección física del inmueble.'): 'CP   ',
    ('CautelaCondicionanteAEV', 'DR - Cautela derivada de la ausencia de documentación registral adecuada o suficiente.'): 'DR   ',
    ('CautelaCondicionanteAEV', 'DUE - Cautela derivada de la ausencia de documentación relativa al uso o explotación del inmueble.'): 'DUE  ',
    ('CautelaCondicionanteAEV', 'DPO - Cautela derivada de la ausencia de documentación relativa al proyecto o la obra.'): 'DPO  ',
    ('CautelaCondicionanteAEV', 'ODC - Cautela derivada de la ausencia de algún otro tipo de documentación o comprobación.'): 'ODC  ',
    ('CautelaCondicionanteAEV', 'DIF - Cautela derivada de la existencia de diferencias entre la realidad observada y lo indicado en la documentación disponible.'): 'DIF  ',
    ('CautelaCondicionanteAEV', 'URB - Cautela derivada de la existencia de alguna situación urbanística reseñable.'): 'URB  ',
    ('CautelaCondicionanteAEV', 'OTR - Cautela derivada de la existencia de otro tipo de situaciones o circunstancias reseñables.'): 'OTR  ',
    ('CautelaCondicionanteAEV', 'CND - Cautela de código genérico'): 'CND  ',
    ('CautelaCondicionanteAEV', 'MER - Cautela derivada de situaciones de mercado'): 'MER  ',
    ('CautelaAdvertenciaAEV', 'DUE - Cautela derivada de la ausencia de documentación relativa al uso o explotación del inmueble.'): 'DUE  ',
    ('CautelaAdvertenciaAEV', 'DPO - Cautela derivada de la ausencia de documentación relativa al proyecto o la obra.'): 'DPO  ',
    ('CautelaAdvertenciaAEV', 'ODC - Cautela derivada de la ausencia de algún otro tipo de documentación o comprobación.'): 'ODC  ',
    ('CautelaAdvertenciaAEV', 'DIF - Cautela derivada de la existencia de diferencias entre la realidad observada y lo indicado en la documentación disponible.'): 'DIF  ',
    ('CautelaAdvertenciaAEV', 'URB - Cautela derivada de la existencia de alguna situación urbanística reseñable.'): 'URB  ',
    ('CautelaAdvertenciaAEV', 'OTR - Cautela derivada de la existencia de otro tipo de situaciones o circunstancias reseñables.'): 'OTR  ',
    ('CautelaAdvertenciaAEV', 'MER - Cautela derivada de situaciones de mercado'): 'MER  ',
    ('CautelaAdvertenciaAEV', 'ADV - Cautela de código genérico'): 'ADV  ',
    ('SituacionArrendamiento', 'DICON - Disponemos de contrato y recibo'): 'DICON',
    ('SituacionArrendamiento', 'COREC - Conocemos renta y condiciones. No disponemos de contrato ni recibo.'): 'COREC',
    ('SituacionArrendamiento', 'NIREN - Ni renta ni contrato ni recibo'): 'NIREN',
    ('SituacionArrendamiento', 'NOCON - No contrato si recibo y duración'): 'NOCON',
    ('SituacionArrendamiento', 'SICON - Si contrato no recibo'): 'SICON',
    ('SituacionArrendamiento', 'INQUI - Inquilino compra inmueble'): 'INQUI',
    ('SituacionArrendamiento', 'COIND - Contrato indefinido sin act. Rentas'): 'COIND',
    ('LicenciaObras', 'SINOC - SI. No condicionada o condicionada leve'): 'SINOC',
    ('LicenciaObras', 'SICOG - SI. Condicionada grave'): 'SICOG',
    ('LicenciaObras', 'NOPUE - NO. Puede ser concedida'): 'NOPUE',
    ('LicenciaObras', 'NOPSC - NO. No puede ser concedida'): 'NOPSC',
    ('LicenciaObras', 'OTRAC - Otra casuiística'): 'OTRAC',
    ('LicenciaFuncionamiento', 'LICSI - SI'): 'LICSI',
    ('LicenciaFuncionamiento', 'LICNO - NO. Puede concederse'): 'LICNO',
    ('LicenciaFuncionamiento', 'LINOP - NO. No puede concederse'): 'LINOP',
    ('LicenciaFuncionamiento', 'LIOTC - Otra casuiística'): 'LIOTC',
    ('ProyectoObra', 'SIVIS - SI. Visado'): 'SIVIS',
    ('ProyectoObra', 'SNVIS - SI. No visado o incompleto'): 'SNVIS',
    ('ProyectoObra', 'NOEIV - NO'): 'NOEIV',
    ('ProyectoObra', 'OTCSU - Otra casuiística'): 'OTCSU',
    ('CertificacionObras', 'SICAR - SI'): 'SICAR',
    ('CertificacionObras', 'NOCAR - NO'): 'NOCAR',
    ('CertificacionObras', '(vacío) - Otra casuiística'): '     ',
    ('ContratoObra', 'SCONT - SI'): 'SCONT',
    ('ContratoObra', 'NCONT - NO'): 'NCONT',
    ('ContratoObra', 'COCAS - Otra casuiística'): 'COCAS',
    ('SeguroDecenalCivil', 'SEGSI - SI'): 'SEGSI',
    ('SeguroDecenalCivil', 'SEGNO - NO'): 'SEGNO',
    ('SeguroDecenalCivil', 'SEGOC - Otra casuiística'): 'SEGOC',
    ('IdentificacionSuperficies', 'COINC - Coincide la superficie edificada y la de la parcela'): 'COINC',
    ('IdentificacionSuperficies', 'A<4LE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación < 4 años legalizable'): 'A<4LE',
    ('IdentificacionSuperficies', 'A<4NL - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación < 4 años no legalizable.'): 'A<4NL',
    ('IdentificacionSuperficies', 'A>4SE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación > 4 años sin expediente sancionador.'): 'A>4SE',
    ('IdentificacionSuperficies', 'A>4CE - No coincide la superficie edificada en un % mayor del justificable. Ampliado edificada original sin inscribir. Antigüedad ampliación > 4 años con expediente sancionador'): 'A>4CE',
    ('IdentificacionSuperficies', 'N<4LE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación < 4 años legalizable'): 'N<4LE',
    ('IdentificacionSuperficies', 'N<4NL - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación < 4 años no legalizable'): 'N<4NL',
    ('IdentificacionSuperficies', 'N>4SE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad edificación > 4 años sin expediente sancionador'): 'N>4SE',
    ('IdentificacionSuperficies', 'N>4CE - No coincide la superficie edificada en un % mayor del justificable. No ampliada edificación original. Antigüedad ampliación > 4 años con expediente sancionador'): 'N>4CE',
    ('IdentificacionSuperficies', 'ESLEG - No coincide la superficie edificada en un % mayor del justificable. Entreplanta o sótano legalizable (solo locales y naves)'): 'ESLEG',
    ('IdentificacionSuperficies', 'ESNLE - No coincide la superficie edificada en un % mayor del justificable. Entreplanta o sótano no legalizable (solo locales y naves).'): 'ESNLE',
    ('IdentificacionSuperficies', 'MSUPA - No coincide superficie parcela % > justificable. Mayor superficie parcela.'): 'MSUPA',
    ('IdentificacionSuperficies', 'MSUPE - No coincide ni superficie de parcela ni edificada en % > justificable. Mayor superficie parcela y edificada.'): 'MSUPE',
    ('IdentificacionSuperficies', 'NSUPA - No consta la superficie. La superficie de parcela'): 'NSUPA',
    ('IdentificacionSuperficies', 'NSUED - No consta la superficie. La superficie edificada'): 'NSUED',
    ('IdentificacionSuperficies', 'NSUPE - No consta la superficie. Ni la superficie edificada ni la de parcela'): 'NSUPE',
    ('IdentificacionLinderos', 'COINC - Coinciden'): 'COINC',
    ('IdentificacionLinderos', 'DUDID - No coinciden o imprecisos. Dudas identificación.'): 'DUDID',
    ('IdentificacionLinderos', 'NODSI - No coinciden o imprecisos. No dudas identificación. Sin referencia catastral'): 'NODSI',
    ('IdentificacionLinderos', 'NODCO - No coinciden o imprecisos. No dudas identificación. Con referencia catastral'): 'NODCO',
    ('IdentificacionLocalizacion', 'COINC - Coinciden o no coinciden pero se han comprobado fehacientemente el cambio de denominación'): 'COINC',
    ('IdentificacionLocalizacion', 'DUDID - No coinciden y/o son imprecisos. Dudas identificación.'): 'DUDID',
    ('IdentificacionLocalizacion', 'NODSI - No coinciden y/o son imprecisos. No dudas identificación. Sin referencia catastral.'): 'NODSI',
    ('IdentificacionLocalizacion', 'NODCO - No coinciden y/o son imprecisos. No dudas identificación. Con referencia catastral.'): 'NODCO',
    ('IdentificacionDescripcion', 'COINC - Coincide'): 'COINC',
    ('IdentificacionDescripcion', 'DUDID - No coinciden o imprecisos. Dudas identificación'): 'DUDID',
    ('IdentificacionDescripcion', 'NODUD - No coinciden o imprecisos. No dudas identificación'): 'NODUD',
    ('ComprobacionLinderos', 'NODES - No se describen linderos comprobables en la documentación aportada'): 'NODES',
    ('ComprobacionLinderos', 'NOCOI - Los linderos descritos en documentación no coinciden con los comprobados por el tasador'): 'NOCOI',
    ('ComprobacionLinderos', 'SICOI - Los linderos descritos en documentación si coinciden con los comprobados por el tasador'): 'SICOI',
    ('UnidadesRegistralesFuncionales', 'NO - NO'): 'NO   ',
    ('UnidadesRegistralesFuncionales', 'SRECO - SI. Registrales. Es posible desglosar sus valores. Coinciden unidades registrales con funcionales.'): 'SRECO',
    ('UnidadesRegistralesFuncionales', 'SREUF - SI. Registrales. Es posible desglosar sus valores. Es una unidad funcional.'): 'SREUF',
    ('UnidadesRegistralesFuncionales', 'SREUA - SI. Registrales. Es posible desglosar sus valores. Unidad funcional arrendada.'): 'SREUA',
    ('UnidadesRegistralesFuncionales', 'SREGT - SI. Registrales. Es posible desglosar sus valores. Garaje y/o trastero no anexo.'): 'SREGT',
    ('UnidadesRegistralesFuncionales', 'SRNDS - SI. Registrales. No es posible desglosar sus valores. Por desconocer la situación exacta de cada unidad.'): 'SRNDS',
    ('UnidadesRegistralesFuncionales', 'SRNDA - SI. Registrales. No es posible desglosar sus valores. Por depreciarse si se agrega.'): 'SRNDA',
    ('UnidadesRegistralesFuncionales', 'SFDES - SI. Funcionales. Es posible desglosar sus valores.'): 'SFDES',
    ('UnidadesRegistralesFuncionales', 'SFDGA - SI. Funcionales. Es posible desglosar sus valores, Garaje y/o trastero anexo.'): 'SFDGA',
    ('UnidadesRegistralesFuncionales', 'SREFU - SI. Registrales y Funcionales. Es posible desglosar sus valores.'): 'SREFU',
    ('DocumentacionContable', 'SILEG - SI. Si, legal de los 2 años anteriores o previsiones últimos 3 años para distinto de terminado o antigüedad < 2 años'): 'SILEG',
    ('DocumentacionContable', 'SNOLE - SI. Si pero no legal de los 2 años anteriores o no previsiones de los últimos 3 años para distinto de terminado o antigüedad < 2 años'): 'SNOLE',
    ('DocumentacionContable', 'NOLEG - NO'): 'NOLEG',
    ('DocumentacionContable', 'DOOCA - Otra casuiística'): 'DOOCA',
    ('DocumentacionAprovechamientoUrb', 'DACOM - Completa'): 'DACOM',
    ('DocumentacionAprovechamientoUrb', 'DAUNO - NO'): 'DAUNO',
    ('DocumentacionDerechosRiego', 'DDCOM - Completa'): 'DDCOM',
    ('DocumentacionDerechosRiego', 'DDNOC - No o incompleta'): 'DDNOC',
    ('DocumentacionEstatutos', 'DESCO - Completa'): 'DESCO',
    ('DocumentacionEstatutos', 'DESIN - No o incompleta'): 'DESIN',
    ('DocumentacionRegimenExplotacion', 'DRECO - Completa'): 'DRECO',
    ('DocumentacionRegimenExplotacion', 'DRENO - No o incompleta'): 'DRENO',
    ('DocumentacionRendimientos', 'DRCOM - Completa'): 'DRCOM',
    ('DocumentacionRendimientos', 'DRNOC - No o incompleta'): 'DRNOC',
    ('TipoCalefaccionInforme', 'CEN - Centralizada'): 'CEN  ',
    ('TipoCalefaccionInforme', 'IND - Individual'): 'IND  ',
    ('TipoCalefaccionInforme', 'NOD - No Dispone'): 'NOD  ',
    ('ContratoArrendamiento', '01 - SI SOBRE LA TOTALIDAD DEL INMUEBLE'): '01',
    ('ContratoArrendamiento', '02 - NO CONTRATO PERO SI COMPROMISO DE FIRMA CONTRATO'): '02',
    ('ContratoArrendamiento', '03 - NO'): '03',
    ('EstadoEdificacionUso', 'T - Terminado'): 'T',
    ('EstadoEdificacionUso', 'C - Construcción'): 'C',
    ('EstadoEdificacionUso', 'R - Rehabilitación'): 'R',
    ('TipoDatoRegistral', '1 - Datos registrales'): 1,
    ('TipoDatoRegistral', '2 - División horizontal'): 2,
    ('TipoDatoRegistral', '3 - NºOrden Proyecto'): 3,
    ('OcupadoInmueble', '1 - Si'): 1,
    ('OcupadoInmueble', '0 - No'): 0,
    ('OcupadoInmueble', '2 - Se desconoce'): 2,
    ('TipologiaAevVivienda', 'V1 - Unifamiliar Aislada'): 'V1',
    ('TipologiaAevVivienda', 'V2 - Unifamiliar Pareada'): 'V2',
    ('TipologiaAevVivienda', 'V3 - Unifamiliar Adosada'): 'V3',
    ('TipologiaAevVivienda', 'V4 - Plurifamiliar Bloque abierto'): 'V4',
    ('TipologiaAevVivienda', 'V5 - Plurifamiliar Manzana cerrada'): 'V5',
    ('TipologiaAevGaraje', 'G1 - Plaza de aparcamiento parte de un local de garaje.'): 'G1',
    ('TipologiaAevGaraje', 'G2 - Local de aparcamiento sin división en plazas independientes.'): 'G2',
    ('TipologiaAevGaraje', 'G3 - Local de aparcamiento sin división en plazas que es edificio completo'): 'G3',
    ('TipologiaAevGaraje', 'G4 - Plaza de aparcamiento en superficie exterior'): 'G4',
    ('EmplazamientoVial', 'PK - P.k.'): 'PK   ',
    ('EmplazamientoVial', 'NR - Nº'): 'NR   ',
    ('EmplazamientoVial', 'BL - Bloque'): 'BL   ',
    ('EmplazamientoVial', 'PO - Portal'): 'PO   ',
    ('EmplazamientoVial', 'ES - Escalera'): 'ES   ',
    ('EmplazamientoVial', 'PL - Planta'): 'PL   ',
    ('EmplazamientoVial', 'PI - Piso'): 'PI   ',
    ('EmplazamientoVial', 'PT - Puerta'): 'PT   ',
    ('EmplazamientoVial', 'PA - Parcela'): 'PA   ',
    ('EmplazamientoVial', 'NA - Nave'): 'NA   ',
    ('EmplazamientoVial', 'OF - Oficina'): 'OF   ',
    ('EmplazamientoVial', 'VI - Vivienda'): 'VI   ',
    ('EmplazamientoVial', 'LO - Local'): 'LO   ',
    ('EmplazamientoVial', 'AP - Apartamento'): 'AP   ',
    ('EmplazamientoVial', 'AD - Adosado'): 'AD   ',
    ('EmplazamientoVial', 'AT - Ático'): 'AT   ',
    ('EmplazamientoVial', 'CA - Caserío'): 'CA   ',
    ('EmplazamientoVial', 'CH - Chalet'): 'CH   ',
    ('EmplazamientoVial', 'DU - Dúplex'): 'DU   ',
    ('EmplazamientoVial', 'ED - Edificio'): 'ED   ',
    ('EmplazamientoVial', 'EST - Estudio'): 'EST  ',
    ('EmplazamientoVial', 'FI - Finca'): 'FI   ',
    ('EmplazamientoVial', 'URB - Urbanización'): 'URB  ',
    ('EmplazamientoVial', 'TE - Terreno'): 'TE   ',
    ('EmplazamientoVial', 'SOLAR - Solar'): 'SOLAR',
    ('EmplazamientoVial', 'TERRE - Terreno'): 'TERRE',
    ('EmplazamientoVial', 'POLIG - Polígono'): 'POLIG',
    ('EmplazamientoVial', 'MANZA - Manzana'): 'MANZA',
    ('EmplazamientoVial', 'SECTO - Sector'): 'SECTO',
    ('EmplazamientoVial', 'CSA - Casa'): 'CSA  ',
    ('EmplazamientoVial', 'DT - Dpto.'): 'DT   ',
    ('EmplazamientoVial', 'LTE - Lote'): 'LTE  ',
    ('EmplazamientoVial', 'SI - Sitio'): 'SI   ',
    ('EmplazamientoVial', 'Pzg - PZG'): 'Pzg  ',
    ('EmplazamientoVial', 'Para - PARADERO'): 'Para ',
    ('EmplazamientoVial', 'Km - KILÓMETRO'): 'Km   ',
    ('EmplazamientoVial', 'TRA - Trastero'): 'TRA  ',
    ('AireAcondicionadoInforme', '01 - No Tiene'): '01   ',
    ('AireAcondicionadoInforme', '02 - Individual'): '02   ',
    ('AireAcondicionadoInforme', '03 - Central'): '03   ',
}


ALL_CATALOG_ENUMS: tuple[type[Enum], ...] = (
    TipoInstrumento,
    TipoCalle,
    TipoViaCatastro,
    GrupoFinalidad,
    DisposicionObra,
    TipoGastoConstruccion,
    TipoValoracionRustica,
    CoeficienteHomogeneizacion,
    TipoIncidencia,
    TerritorialBancaria,
    ZonaIaemi,
    TipoUsoPartes,
    TipoUsoEdificios,
    TipoUsoTerrenos,
    TipoUsoFincasRusticas,
    TipoUsoOtrasTasaciones,
    DatosAuxAcristala,
    DatosAuxActividad,
    DatosAuxAireacond,
    DatosAuxAparcexter,
    DatosAuxAparcinter,
    DatosAuxAseos,
    DatosAuxCaldera,
    DatosAuxCalefaccio,
    DatosAuxCarpexter,
    DatosAuxCarpinter,
    DatosAuxCombustiaa,
    DatosAuxCombustibl,
    DatosAuxComunicaci,
    DatosAuxCubierta,
    DatosAuxDatostelef,
    DatosAuxDestinoact,
    DatosAuxDisposicio,
    DatosAuxDistancias,
    DatosAuxEmisoraa,
    DatosAuxEmisorcal,
    DatosAuxEmplazamie,
    DatosAuxEntidadfin,
    DatosAuxEquipamien,
    DatosAuxEstadocon,
    DatosAuxEstadoedi,
    DatosAuxEstadotrga,
    DatosAuxEstadoviv,
    DatosAuxEstancias,
    DatosAuxEstructura,
    DatosAuxFachadprin,
    DatosAuxGasnatural,
    DatosAuxInmobiliar,
    DatosAuxInstalext,
    DatosAuxKwcontrata,
    DatosAuxPavimentos,
    DatosAuxPlanta,
    DatosAuxPosicion,
    DatosAuxPuertaent,
    DatosAuxSeguredi,
    DatosAuxSegurinter,
    DatosAuxSitiosinte,
    DatosAuxSoctasacio,
    DatosAuxTelefono,
    DatosAuxTipinstala,
    DatosAuxTipmanzana,
    DatosAuxTipoaltura,
    DatosAuxTipoedifi,
    DatosAuxTipoficina,
    DatosAuxTipoplaza,
    DatosAuxTipportal,
    DatosAuxTipportero,
    DatosAuxTransporte,
    DatosAuxUsos,
    DatosAuxVentilacio,
    AuxTriaNivelYEntorno,
    AuxTriaSituacionYTipo,
    AuxTriaCalidadYFachada,
    TipoInmuebleBE2014,
    SituacionPlaneamiento,
    FinalidadBE,
    DocumentacionRegistral,
    TipoSueloUrbanistico,
    ClasificacionSueloDetalle,
    ComprobacionAfeccionUrbanistica,
    EstadoUrbanizacion,
    EstadoGestionUrbanistica,
    TipoGestionUrbanistica,
    AdecuacionOrdenacionUrbanistica,
    AdecuacionUsosUrbanisticos,
    ProteccionUrbanistica,
    UsoSueloNoUrbanizable,
    ConstruidoNormativaAnterior,
    SituacionFueraOrdenacion,
    DisconformidadUsos,
    DisconformidadVolumen,
    PlaneamientoEstudioDetalle,
    PlaneamientoPAU,
    PlaneamientoCompensacion,
    PlaneamientoPERI,
    PlaneamientoPlanParcial,
    PlaneamientoUrbanizacion,
    PlaneamientoOtrosInstrumentos,
    RegimenProteccionPublica,
    TipoTasacionBE2014,
    MetodoValoracionBE,
    TipoClienteBE2014,
    OtrosBienesTasadosBE,
    CautelaCondicionanteAEV,
    CautelaAdvertenciaAEV,
    SituacionArrendamiento,
    LicenciaObras,
    LicenciaFuncionamiento,
    ProyectoObra,
    CertificacionObras,
    ContratoObra,
    SeguroDecenalCivil,
    IdentificacionSuperficies,
    IdentificacionLinderos,
    IdentificacionLocalizacion,
    IdentificacionDescripcion,
    ComprobacionLinderos,
    UnidadesRegistralesFuncionales,
    DocumentacionContable,
    DocumentacionAprovechamientoUrb,
    DocumentacionDerechosRiego,
    DocumentacionEstatutos,
    DocumentacionRegimenExplotacion,
    DocumentacionRendimientos,
    TipoCalefaccionInforme,
    ContratoArrendamiento,
    EstadoEdificacionUso,
    TipoDatoRegistral,
    OcupadoInmueble,
    TipologiaAevVivienda,
    TipologiaAevGaraje,
    EmplazamientoVial,
    AireAcondicionadoInforme,
)


def to_tasa_code(enum_value: Enum, *, strip: bool = False) -> str | int:
    """Convierte un valor de Enum de catálogo TASA a su código original exacto de FoxPro (.dbf).

    Args:
        enum_value: Instancia de cualquiera de los Enums definidos en este módulo.
        strip: Si es True y el código es `str`, recorta los espacios de relleno finales de FoxPro
            (manteniendo siempre los ceros a la izquierda como `'01'`). Por defecto False para
            devolver exactamente el ancho/padding original `C(n)` de la columna `.dbf`.
    """
    if not isinstance(enum_value, Enum):
        raise TypeError(f"Se esperaba una instancia de Enum de TASA, recibido: {type(enum_value).__name__}")
    key = (type(enum_value).__name__, str(enum_value.value))
    if key not in TASA_RAW_CODE_MAP:
        raise KeyError(f"Valor de catálogo no encontrado en TASA_RAW_CODE_MAP: {key!r}")
    raw = TASA_RAW_CODE_MAP[key]
    if strip and isinstance(raw, str):
        return raw.strip()
    return raw


class ExpedienteCatalogosEjemplo(BaseModel):
    """Modelo Pydantic v2 de ejemplo para extracción estructurada (Structured Outputs) de un expediente TASA."""

    tipo_instrumento: TipoInstrumento = Field(
        description="Tipo de instrumento de la tasación (Partes, Edificios, Terrenos, Fincas Rústicas u Otras)."
    )
    uso_parte: Optional[TipoUsoPartes] = Field(
        default=None,
        description="Uso principal del inmueble cuando el instrumento es PARTES (p. ej. Residencial, Comercial, Garaje/Anexo)."
    )
    uso_edificio: Optional[TipoUsoEdificios] = Field(
        default=None,
        description="Uso principal del edificio cuando el instrumento es EDIFICIOS."
    )
    uso_terreno: Optional[TipoUsoTerrenos] = Field(
        default=None,
        description="Uso principal del terreno cuando el instrumento es TERRENOS."
    )
    grupo_finalidad: GrupoFinalidad = Field(
        description="Grupo de finalidad de la tasación conforme a la Orden ECO."
    )
    finalidad_be: Optional[FinalidadBE] = Field(
        default=None,
        description="Finalidad específica según la codificación del Banco de España."
    )
    tipo_inmueble_be: Optional[TipoInmuebleBE2014] = Field(
        default=None,
        description="Tipología oficial del inmueble según clasificación del Banco de España 2014."
    )
    tipo_tasacion_be: Optional[TipoTasacionBE2014] = Field(
        default=None,
        description="Tipo de tasación y metodología ECO 805/2003."
    )
    metodo_valoracion_be: Optional[MetodoValoracionBE] = Field(
        default=None,
        description="Método principal de valoración empleado (Comparación, Coste, Residual, Actualización, VML)."
    )
    tipo_via_catastro: Optional[TipoViaCatastro] = Field(
        default=None,
        description="Tipo de vía normalizado Catastro/INE (p. ej. CL - CALLE, AV - AVENIDA)."
    )
    tipo_suelo: Optional[TipoSueloUrbanistico] = Field(
        default=None,
        description="Clasificación urbanística básica del suelo (Urbano, Urbanizable o No urbanizable)."
    )
    clasificacion_suelo_detalle: Optional[ClasificacionSueloDetalle] = Field(
        default=None,
        description="Clasificación urbanística detallada del suelo (consolidado, no consolidado, delimitado, etc.)."
    )
    situacion_planeamiento: Optional[SituacionPlaneamiento] = Field(
        default=None,
        description="Estado y aprobación del planeamiento urbanístico aplicable."
    )
    regimen_proteccion_publica: Optional[RegimenProteccionPublica] = Field(
        default=None,
        description="Indica si el inmueble está sujeto a régimen de protección pública (VPO / VPP)."
    )
    documentacion_registral: Optional[DocumentacionRegistral] = Field(
        default=None,
        description="Disponibilidad y suficiencia de la nota simple o certificación registral."
    )
    situacion_arrendamiento: Optional[SituacionArrendamiento] = Field(
        default=None,
        description="Estado de ocupación o arrendamiento y documentación de renta disponible."
    )
    estado_conservacion: Optional[DatosAuxEstadocon] = Field(
        default=None,
        description="Estado general de conservación del inmueble (Bueno, Regular, Malo, etc.)."
    )
    estado_edificio: Optional[DatosAuxEstadoedi] = Field(
        default=None,
        description="Estado de conservación del edificio."
    )
    estructura: Optional[DatosAuxEstructura] = Field(
        default=None,
        description="Tipología estructural del edificio (Hormigón Armado, Metálica, Madera, etc.)."
    )
    cubierta: Optional[DatosAuxCubierta] = Field(
        default=None,
        description="Tipología de cubierta del edificio."
    )
    fachada_principal: Optional[DatosAuxFachadprin] = Field(
        default=None,
        description="Material o acabado de la fachada principal."
    )
    carpinteria_exterior: Optional[DatosAuxCarpexter] = Field(
        default=None,
        description="Material de la carpintería exterior (Aluminio, PVC, Madera, etc.)."
    )
    pavimentos: Optional[DatosAuxPavimentos] = Field(
        default=None,
        description="Tipo principal de pavimento interior."
    )
    calefaccion: Optional[TipoCalefaccionInforme] = Field(
        default=None,
        description="Sistema de calefacción en UINFORME.TIPOCALEF C(5) (Centralizada, Individual, No Dispone)."
    )
    aire_acondicionado: Optional[AireAcondicionadoInforme] = Field(
        default=None,
        description="Sistema de aire acondicionado en UINFORME.AIREACOND C(5) (No Tiene, Individual, Central)."
    )
    estado_edificacion_uso: Optional[EstadoEdificacionUso] = Field(
        default=None,
        description="Estado de edificación/uso en IDENTIF.ESTADOTAS y UNID.ESTADOUSO C(1) (Terminado, Construcción, Rehabilitación)."
    )
    contrato_arrendamiento: Optional[ContratoArrendamiento] = Field(
        default=None,
        description="Existencia de contrato de arrendamiento en IDENTI1.CONTARREND C(2)."
    )
    ocupado_inmueble: Optional[OcupadoInmueble] = Field(
        default=None,
        description="Indicador de ocupación en GDOCLEG.OCUPADO N(1) (Sí, No, Se desconoce)."
    )
    tipo_dato_registral: Optional[TipoDatoRegistral] = Field(
        default=None,
        description="Tipo de dato registral en IDENTIF.TIPDATREGI N(1)."
    )
    emplazamiento_dato1: Optional[EmplazamientoVial] = Field(
        default=None,
        description="Tipo de emplazamiento vial en IDENTIF.DATO1ID C(5) (NR - Nº, PL - Planta, PT - Puerta, etc.)."
    )
    calidad_y_fachada_tria: Optional[AuxTriaCalidadYFachada] = Field(
        default=None,
        description="Valoración TRIA de calidad de construcción o longitud de fachada."
    )
