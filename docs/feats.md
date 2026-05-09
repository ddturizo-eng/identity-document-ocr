# OCR-Lab — Log de Features Implementadas

**Fecha:** 8 de mayo de 2026  
**Objetivo:** Integración completa del pipeline OCR con clasificador automático, API REST, backend Java y frontend para documentos de identidad colombianos.

---

## 1. Clasificador Automático de Documentos

### Problema
El pipeline tenía un `TODO` sin implementar en `_resolve_document_type`. Cuando el hint era `AUTO`, simplemente asumía `CEDULA_DIGITAL`.

### Solución
Se integró `DocumentClassifier` en el pipeline con flujo completo:

```
Imagen BGR → Clasificador (HSV + OCR ancla) → Tipo detectado
                                                   ↓
                                          Resolver DocumentType
```

### Cómo funciona
- **Señal 1 — Color HSV:** Analiza el color dominante de la imagen para distinguir entre tipos
- **Señal 2 — Texto ancla (OCR Tesseract rápido):** Confirma mediante texto en zona superior
- **Tabla de confianza combinada:**
  - Ambas señales coinciden → confianza 0.60-0.95
  - Solo ancla → 0.65-0.75
  - Solo color → 0.40-0.70
- **Discrepancia operador vs clasificador:** Si el clasificador tiene confianza ≥ 0.80, gana el clasificador
- **Fallback:** Si no se puede clasificar, usa `CEDULA_DIGITAL` por defecto

### Archivos modificados
- `pipeline/ocr_pipeline.py` — Nuevos métodos `_resolve_document_type`, `_classify_document`
- `ocr/classification/document_classifier.py` — Lógica completa de clasificación

---

## 2. Calibración HSV para CC Amarilla (Antigua)

### Problema
El clasificador detectaba CC Antiguas como `tarjeta_identidad` porque el rango HSV de amarillo era demasiado restrictivo (exigía saturación S ≥ 80).

### Diagnóstico
Medición real de color en imágenes de CC Antigua:
- H (tono): 14-22 → dentro del rango ✅
- S (saturación): 16-29 → muy por debajo del umbral de 80 ❌

Las CC Antiguas tienen amarillos envejecidos/opacos de baja saturación.

### Solución
Rango HSV ajustado:

| Parámetro | Antes | Después |
|-----------|-------|---------|
| H (tono) | [15, 35] | [10, 42] |
| S (saturación) | [80, 255] | [**15**, 255] |
| V (brillo) | [100, 255] | [100, 255] |

### Resultado
- `cara1.jpeg` → `cedula_amarilla` ✅ (confianza 0.70)
- `cara2.jpeg` → `cedula_amarilla` ✅ (confianza 0.70)

---

## 3. Campos Individuales para VOTANTES

### Problema
El `DocumentResult` solo tenía `nombres` y `apellidos` como bloques completos. La base de datos recibe campos separados: primer nombre, segundo nombre, primer apellido, segundo apellido.

### Solución
Nuevos campos en `DocumentResult` y método `split_nombres_apellidos()`:

```python
result.primer_nombre   # "DANIEL"
result.segundo_nombre  # "DAVID"
result.primer_apellido # "TURIZO"
result.segundo_apellido # "CHACON"
```

### Cómo funciona
- El método `split_nombres_apellidos()` divide los bloques por espacios
- Se llama automáticamente en el pipeline después de combinar resultados
- Los campos 4 se incluyen en `to_dict()` y en la respuesta JSON de la API

### Archivos modificados
- `ocr/models/document_result.py` — Nuevos campos + método `split_nombres_apellidos()`
- `pipeline/ocr_pipeline.py` — Llamada automática a `split_nombres_apellidos()`

---

## 4. Motor PaddleOCR y Preprocesador

### Problema 1: Incompatibilidad de versiones
- PaddleOCR 3.5.0 instalado requería PaddlePaddle 3.x
- PaddlePaddle 2.6.2 instalado → errores `Unknown argument: use_gpu`, `show_log`, `set_optimization_level`

### Solución
Downgrade a PaddleOCR 2.8.1 (compatible con PaddlePaddle 2.6.2):
```bash
pip install paddleocr==2.8.1
```

### Problema 2: CLAHE fusiona palabras
El preprocesador convertía la imagen a grayscale + CLAHE, causando que PaddleOCR perdiera espacios entre palabras:
- BGR original: `"DANIEL DAVID"` ✅
- Grayscale + CLAHE: `"DANIELDAVID"` ❌

### Solución
El pipeline ahora pasa la imagen **BGR (color)** directamente a PaddleOCR, que lee mejor en color. El preprocesador se usa solo para redimensionar, no para el OCR.

### Archivos modificados
- `pipeline/ocr_pipeline.py` — `_process_side` decodifica BGR y lo pasa al engine
- `ocr/engines/paddle_engine.py` — Restaurado a API 2.x (use_gpu, show_log, cls)
- `ocr/engines/tesseract_engine.py` — Fix para imágenes ya en grayscale

---

## 5. Parser de Cédula Digital (CC Nueva)

### Problemas y Correcciones

| Bug | Causa | Fix |
|-----|-------|-----|
| `apellidos = "NUIP1.052.041.109"` | `_extract_labeled_field` aceptaba líneas con dígitos | Rechazar candidatos que contengan dígitos |
| `fecha_nacimiento = null` | `_parse_date_spanish` no aceptaba `13JUN2006` sin separadores | Agregar regex para formato `DDMMMYYYY` |
| `sexo = null` | Buscaba solo 3 líneas después de "Sexo", pero COL y estatura se interponen | Ampliar a 6 líneas de búsqueda |
| `lugar_nacimiento = null` | Buscaba "lugar de nacimiento" exacto, OCR producía "Lugar denacimiento" | Usar búsqueda parcial de keywords |

### Cambio estructural
El parser ahora intenta **MRZ primero** (más confiable para CC digital) y usa etiquetas como fallback.

---

## 6. API REST FastAPI

### Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del sistema y motor OCR |
| GET | `/types` | Tipos de documentos soportados |
| POST | `/scan` | Escanear documento (multipart: front, back?, doc_type) |

### Flujo del POST `/scan`
```
Cliente → FastAPI → Pipeline → PaddleOCR → Parser → DocumentResult
                                                              ↓
                                              split_nombres_apellidos()
                                                              ↓
                                                     JSON response
```

### Mejoras
- `CapturedImage` ahora incluye `side`, `source_type`, `filename`
- Tesseract como fallback si PaddleOCR no está disponible
- Validación de tipos de archivo (JPEG/PNG/BMP/WebP)

---

## 7. Backend Java con Javalin

### Arquitectura

```
Frontend → POST /api/scan (multipart) → Javalin (puerto 8080)
                                              ↓
                                         OcrPythonService
                                              ↓
                                     POST /scan → FastAPI (puerto 8000)
                                              ↓
                                         ScanResult → Votante
                                              ↓
                                     ConcurrentHashMap (in-memory)
                                              ↓
                                        JSON response
```

### Estructura de paquetes
```
co.ocr.lab/
├── Main.java              # Servidor Javalin + endpoints
├── model/
│   ├── Votante.java       # POJO con @JsonProperty para snake_case
│   └── ScanResult.java    # @JsonIgnoreProperties + @JsonProperty
├── service/
│   └── OcrPythonService.java  # HTTP client a API Python
└── repository/
    └── VotanteRepository.java # Almacenamiento en memoria
```

### Características
- **CORS habilitado** (`anyHost()`) para frontend
- **Serialización JSON con snake_case** via `@JsonProperty`
- **Base de datos en memoria** (ConcurrentHashMap) — preparado para migrar a PostgreSQL
- **Timeout de conexión** 5s hacia API Python

---

## 8. Frontend HTML+CSS+JS

### Diseño
- **Header:** Logo + badges AES-256/Sesión Segura + avatar
- **Sidebar:** Stepper vertical (Escaneo, Validación, Confirmación)
- **Selector de documento:** Pills horizontales (CC, CE, TI, Extranjero)
- **Zona de captura:** Brackets animados, línea de escaneo, botones (Cámara, Escáner, Subir Archivo)
- **Panel OCR:** 7 campos con indicadores de confianza
- **Bottom nav:** Dock flotante con 5 iconos
- **Footer:** Hash de integridad, status, terminal ID, versión

### Flujo de captura
1. Seleccionar tipo de documento (pills)
2. Subir archivo → preview en zona de captura
3. POST multipart a Java (`localhost:8080/api/scan`)
4. Java → Python API → OCR → Parser → Resultado
5. Java → Votante → JSON → Frontend
6. Frontend autocompleta campos con bordes verdes + % confianza

### Campos autocompletados
| Campo | Fuente JSON |
|-------|-------------|
| Primer Nombre | `data.primer_nombre` |
| Segundo Nombre | `data.segundo_nombre` |
| Primer Apellido | `data.primer_apellido` |
| Segundo Apellido | `data.segundo_apellido` |
| NUIP | `data.identificacion` |
| Fecha Nacimiento | `data.fecha_nacimiento` |
| Sexo | `data.sexo` |

---

## 9. Correcciones de Integración (Frontend ↔ Java)

| Bug | Causa | Fix |
|-----|-------|-----|
| `Error procesando la imagen` | `data.documentType` indefinido (Java serializa como `document_type`) | Cambiado a `data.document_type` |
| NUIP no se autocompletaba | Java serializa `identificacion`, frontend leía `data.numero` | Cambiado a `data.identificacion` |
| Warning Jetty `Could Not Delete File` | Jetty no puede eliminar archivos temporales en Windows | No afecta funcionalidad, solo warning |

---

## 10. Cómo Ejecutar el Sistema

### Requisitos
- Python 3.11 (en venv)
- Tesseract OCR con `tesseract-ocr-spa`
- Java 17+
- Maven 3.8+

### Arranque (3 terminales)

```bash
# Terminal 1 — API Python (puerto 8000)
venv\Scripts\uvicorn.exe api.main:app --reload --port 8000

# Terminal 2 — Backend Java (puerto 8080)
cd backend-java
mvn compile exec:java -Dexec.mainClass="co.ocr.lab.Main"

# Terminal 3 — Frontend (puerto 3000)
# Abrir frontend/index.html en el navegador
# o: python -m http.server 3000 --directory frontend
```

### Endpoints

| Servicio | URL | Descripción |
|----------|-----|-------------|
| Python API | http://localhost:8000/docs | Swagger UI |
| Java API | http://localhost:8080/api/scan | Scan endpoint |
| Frontend | http://localhost:3000 | Interfaz de usuario |

---

## Resumen de Archivos Creados/Modificados

### Creados
- `docs/feats.md` — Este documento
- `requirements.txt` — Dependencias Python
- `api/main.py` — API REST FastAPI
- `ocr/classification/document_classifier.py` — Clasificador de documentos
- `frontend/index.html` — Interfaz de usuario
- `backend-java/` — Backend Java con Javalin (6 archivos)

### Modificados
- `pipeline/ocr_pipeline.py` — Clasificador + BGR + split_nombres
- `ocr/models/document_result.py` — Campos VOTANTES + split
- `ocr/parsers/cedula_digital_parser.py` — MRZ prioritario + fixes de extracción
- `ocr/engines/paddle_engine.py` — API 2.x compatible
- `ocr/engines/tesseract_engine.py` — Manejo de grayscale
- `ocr/classification/document_classifier.py` — HSV calibrado + anchor_text

### Dependencias Instaladas
```
paddlepaddle==2.6.2
paddleocr==2.8.1
opencv-python>=4.8.0
numpy>=1.24.0
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
pydantic>=2.0.0
```
