# OCR-Lab

Sistema de escaneo y validación de documentos de identidad colombianos para mesas de votación.

## Problema que soluciona

En los procesos de votación, los jurados de mesa deben verificar manualmente la identidad de cada votante, lo que genera largas filas, errores humanos en la digitación de números de documento y riesgos de suplantación. OCR-Lab automatiza la captura y extracción de datos de documentos de identidad colombianos (cédula digital, cédula amarilla, tarjeta de identidad) usando PaddleOCR como motor principal y Tesseract como respaldo, valida los campos extraídos contra formatos esperados, y entrega los datos estructurados vía API REST para integrarse con sistemas de votación electrónica.

## Requisitos del sistema

- Python 3.10+
- Java 21+
- Maven 3.8+
- Tesseract OCR con paquete de idioma español

## Instalación PaddleOCR (motor principal)

PaddleOCR se instala automáticamente con `pip install -r requirements.txt`. La primera vez que se ejecuta descarga los modelos necesarios. Para instalación manual:

```bash
pip install paddlepaddle paddleocr
```

> **Nota:** PaddleOCR es el motor OCR principal. Tesseract se usa únicamente como respaldo cuando PaddleOCR falla.

## Instalación Tesseract

```bash
# Ubuntu/Debian:
sudo apt install tesseract-ocr tesseract-ocr-spa

# Mac:
brew install tesseract tesseract-lang
```

## Arranque completo (3 terminales)

```bash
# Terminal 1 — API Python
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000

# Terminal 2 — Backend Java (Javalin)
cd backend-java
mvn package && java -jar target/backend-java-1.0-SNAPSHOT.jar

# Terminal 3 — Frontend
# Abrir frontend/index.html en el navegador
# O servir con:
python -m http.server 3000 --directory frontend
```

## Estructura del proyecto

```
ocr-lab/
├── main.py                    # CLI existente
├── requirements.txt            # Dependencias Python
├── api/
│   └── main.py                 # API REST FastAPI
├── pipeline/
│   └── ocr_pipeline.py        # Orquestador OCR
├── ocr/
│   ├── classification/
│   │   └── document_classifier.py  # Clasificador de documentos
│   ├── engines/                # Motores OCR (PaddleOCR, Tesseract)
│   ├── parsers/                # Parsers de documentos
│   ├── preprocessing/          # Preprocesamiento de imágenes
│   └── models/                 # Modelos de datos
├── backend-java/              # Backend Java (Javalin)
│   └── src/main/java/co/ocr/lab/
│       ├── Main.java           # Servidor Javalin + endpoints
│       ├── service/            # Lógica de negocio
│       ├── model/              # Modelos de datos
│       └── repository/         # Repositorio en memoria
└── frontend/
    └── index.html              # Interfaz de usuario
```

## Endpoints disponibles

| Servicio | URL | Descripción |
|----------|-----|-------------|
| Python API | http://localhost:8000/docs | Swagger UI automático |
| Java API | http://localhost:8080/api/scan | Endpoint principal (Javalin) |
| Java API | http://localhost:8080/health | Health check Javalin |
| Frontend | http://localhost:3000 | Interfaz de usuario |

## Tipos de documentos soportados

- **Cédula Digital** (CC digital) — Tarjeta de policarbonato 2018+
- **Cédula Amarilla** (CC clásica) — Fondo amarillo
- **Tarjeta de Identidad** (TI) — Para menores de edad
- **Carnet Estudiantil** — Universitarios colombianos

## Uso de la API

```bash
# Health check
curl http://localhost:8000/health

# Escanear con detección automática
curl -X POST http://localhost:8000/scan \
  -F "front=@/ruta/cedula_frente.jpg" \
  -F "doc_type=auto"

# Escanear con reverso (CC amarilla o TI)
curl -X POST http://localhost:8000/scan \
  -F "front=@/ruta/cedula_frente.jpg" \
  -F "back=@/ruta/cedula_reverso.jpg" \
  -F "doc_type=cedula_amarilla"
```

## Respuesta de ejemplo

```json
{
  "document_type": "cedula_digital",
  "status": "complete",
  "overall_confidence": 0.87,
  "classification_confidence": 0.93,
  "errors": [],
  "numero": "1000000000",
  "nombres": "NOMBRES COMPLETOS",
  "apellidos": "APELLIDOS COMPLETOS",
  "primer_nombre": "PRIMER NOMBRE",
  "segundo_nombre": "SEGUNDO NOMBRE",
  "primer_apellido": "PRIMER APELLIDO",
  "segundo_apellido": "SEGUNDO APELLIDO",
  "fecha_nacimiento": "1990-01-01",
  "fecha_expiracion": "2030-01-01",
  "sexo": "M",
  "lugar_nacimiento": "CIUDAD (DEPARTAMENTO)",
  "field_confidence": {
    "numero": 0.91,
    "nombres": 0.88,
    "apellidos": 0.89,
    "sexo": 0.91,
    "fecha_nacimiento": 0.87
  }
}
```

## Tecnologías

- **Backend Python**: FastAPI, PaddleOCR, OpenCV, Tesseract
- **Backend Java**: Javalin 6.x, Jackson, SLF4J
- **Frontend**: HTML5, CSS3, Vanilla JS

## Autor

Daniel Turizo  
Systems Engineering Student — Universidad Popular del Cesar  
GitHub: https://github.com/ddturizo-eng