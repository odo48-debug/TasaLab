# TASA Lab

Interfaz web local para automatizar la cumplimentación de expedientes `.tas` de **TASA** (normativa ECO/805/2003) a partir de:

- El archivo `entrada.tas` del encargo.
- Documentación PDF (Nota Simple, ficha catastral, ordenanzas/planeamiento urbanístico, IBI, contratos, etc.).
- Fotografías de visita.
- Notas de visita (escritas o dictadas por voz en `es-ES`).

Además, obtiene automáticamente **coordenadas** (Catastro OVC / CartoCiudad IGN / OpenStreetMap), calcula **UTM** (`DATUMUTM`, `HUSOUTM`, `ZONAUTM`, `XUTM`, `YUTM`) y genera los **4 planos de situación `PLSIT`** (512×512 JPEG con **IGN PNOA** y **Mapa Base IGN**) sin depender del módulo externo de Google Maps.

> La extensión de navegador para el módulo de testigos no forma parte de este repositorio.

---

## Estructura mínima del proyecto

```text
TasaLab/
├── iniciar_web.bat                     # Arranca la interfaz web local (Windows)
├── requirements.txt                    # Dependencias Python
├── .env.example                        # Plantilla para tu API key de Anthropic
├── webapp/
│   ├── __init__.py
│   ├── app.py                          # Servidor FastAPI local
│   └── static/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── pipeline/
│   ├── __init__.py
│   ├── run_tasacion_completa.py        # Orquestador IA + parcheo determinista
│   ├── schemas_completo.py             # Esquemas Pydantic ECO/805/2003
│   ├── inspect_entrada.py              # Inspector de .tas (TNT/TN, perfil, unidades)
│   └── geo_maps.py                     # Coordenadas Catastro/IGN + 4 mapas PLSIT
├── scripts/
│   └── tas_patcher.py                  # Parcheador seguro de tablas Visual FoxPro (.dbf/.fpt)
└── output/
    ├── tasa_catalogs.py                # Catálogos tipados de TASA
    ├── catalogos_imagenes.json         # Clasificaciones y reglas de escalado de imágenes
    ├── esquema_real.json               # Esquema de columnas para validación
    ├── reglas_obligatorias.json        # Auditoría de reglas obligatorias
    └── catalogos_grandes/
        ├── tm_arbol.json
        ├── registro.json
        ├── auxadver.json
        ├── aevadver.json
        ├── aevadver_ids.json
        └── resrapid.json
```

---

## Requisitos previos

- **Windows** (para usar `iniciar_web.bat`).
- **Python 3.11 o 3.12** ([python.org](https://www.python.org/downloads/windows/)). Marca la opción **"Add Python to PATH"** durante la instalación.
- **API key de Anthropic** propia (se crea en [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)). Cada tasador utiliza la suya.

---

## Instalación paso a paso

1. **Descarga el repositorio** en una carpeta local (por ejemplo `C:\dev\TasaLab`):
   ```powershell
   git clone https://github.com/odo48-debug/TasaLab.git
   cd TasaLab
   ```
   *(También puedes descargarlo como ZIP desde GitHub y descomprimirlo.)*

2. **Crea un entorno virtual (recomendado) e instala las dependencias:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(Si prefieres instalar las librerías en tu Python global, basta con ejecutar `pip install -r requirements.txt`.)*

3. **Configura tu clave de Anthropic:**
   - Copia el archivo `.env.example` y renómbralo a `.env`.
   - Ábrelo con el Bloc de notas y sustituye el valor de ejemplo por tu clave real:
     ```env
     ANTHROPIC_API_KEY=sk-ant-tu-clave-real
     ```

4. **Arranca la aplicación:**
   - Haz doble clic en `iniciar_web.bat`.
   - Si había una instancia previa ocupando el puerto `8000`, el script la cerrará automáticamente.
   - Se abrirá tu navegador en `http://127.0.0.1:8000`.

---

## Flujo de uso

1. Pulsa **+ Nuevo expediente**.
2. Sube el archivo `entrada.tas` (se inspecciona automáticamente para detectar formato `TNT`/`TN`, perfil vivienda/local y unidades pre-creadas).
3. Añade los **PDFs** (Nota Simple, Catastro, ordenanza urbanística, contratos, etc.) y las **fotos de visita**.
4. Escribe o dicta las **notas de visita** (botón **Dictar** en Chrome/Edge, idioma `es-ES`).
5. Pulsa **Analizar y generar .tas** y sigue el progreso en vivo.
6. Revisa y ajusta cualquier campo en las pestañas (resumen, planos de situación, unidades, inspección, tabulado TNT, redacción, evidencias y adjuntos).
7. Pulsa **Aplicar cambios y regenerar .tas** (reconstruye al instante **sin volver a llamar a Claude**) y después **Descargar .tas** para importarlo en TASA.

---

## Privacidad y seguridad

- La aplicación se ejecuta **100 % en local** (`127.0.0.1:8000`); no publica ningún servidor en internet (menos el proceso de Claude)
- El historial de expedientes procesados se guarda localmente en `output/webapp_jobs/`.
- Tanto `.env` (tu API key) como `output/webapp_jobs/` están excluidos en `.gitignore`: **nunca los subas a GitHub**.
- La resolución de coordenadas y los 4 planos `PLSIT` utilizan servicios públicos y gratuitos de España (**Catastro OVC**, **CartoCiudad / IGN PNOA / IGN Base**) con respaldo de **OpenStreetMap / Esri**.

