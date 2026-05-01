"""
main.py

Entry point del sistema OCR-Lab.
"""

import argparse
import json
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="OCR-Lab: Sistema de extraccion de datos"
    )
    parser.add_argument(
        "--image",
        type=str,
        default="images/cedula.jpg",
        help="Ruta a la imagen del documento",
    )
    parser.add_argument(
        "--engine", type=str, choices=["paddle", "tesseract"], default="paddle"
    )
    parser.add_argument(
        "--type",
        type=str,
        choices=["cedula_digital", "cedula_amarilla", "tarjeta_identidad", "auto"],
        default="auto",
    )
    parser.add_argument("--no-preprocess", action="store_true")

    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        logger.error("La imagen no existe: %s", args.image)
        sys.exit(1)

    logger.info("Configurando dependencias...")

    # Preprocesador
    if args.no_preprocess:
        from ocr.preprocessing.base_preprocessor import BasePreprocessor
        import numpy as np
        import cv2

        class NoOpPreprocessor(BasePreprocessor):
            def process(self, image_bytes):
                return cv2.imdecode(
                    np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR
                )

            def process_from_array(self, image):
                return image

        preprocessor = NoOpPreprocessor()
    else:
        from ocr.preprocessing.image_preprocessor import ImagePreprocessor

        preprocessor = ImagePreprocessor(max_width=1920, apply_clahe=True)

    # Motor OCR
    if args.engine == "paddle":
        try:
            from ocr.engines.paddle_engine import PaddleEngine

            engine = PaddleEngine(lang="es", use_gpu=False)
            logger.info("Usando PaddleOCR engine")
        except ImportError:
            logger.error("PaddleOCR no esta instalado.")
            sys.exit(1)
    else:
        try:
            from ocr.engines.tesseract_engine import TesseractEngine

            engine = TesseractEngine(lang="spa", psm=3)
            logger.info("Usando Tesseract engine")
        except ImportError:
            logger.error("Tesseract no esta disponible.")
            sys.exit(1)

    if not engine.is_available():
        logger.error("El motor no esta disponible.")
        sys.exit(1)

    # Pipeline
    from pipeline.ocr_pipeline import OcrPipeline
    from ocr.parsers.parser_factory import ParserFactory

    pipeline_obj = OcrPipeline(
        capture=None,
        preprocessor=preprocessor,
        engine=engine,
        parser_factory=ParserFactory,
    )

    # Entrada
    from ocr.models.document_input import (
        DocumentInput,
        DocumentHint,
        DocumentSide,
        SourceType,
    )

    type_map = {
        "cedula_digital": DocumentHint.CEDULA_DIGITAL,
        "cedula_amarilla": DocumentHint.CEDULA_AMARILLA,
        "tarjeta_identidad": DocumentHint.TARJETA_IDENTIDAD,
        "auto": DocumentHint.AUTO,
    }
    doc_hint = type_map[args.type]

    logger.info("Leyendo imagen: %s", args.image)
    with open(image_path, "rb") as f:
        image_bytes = f.read()

    from ocr.models.document_input import CapturedImage

    front_image = CapturedImage(
        data=image_bytes,
        side=DocumentSide.FRONT,
        source_type=SourceType.FILE,
        filename=image_path.name,
    )

    doc_input = DocumentInput(front=front_image, back=None, document_hint=doc_hint)

    # Ejecutar
    logger.info("Iniciando procesamiento...")
    try:
        result = pipeline_obj.process(doc_input)

        sep = "=" * 60
        print("\n" + sep)
        print("RESULTADO OCR-LAB")
        print(sep)

        print("\nTipo: %s" % result.document_type.value)
        print("Estado: %s" % result.status.value)
        print("Confianza: %.2f" % result.overall_confidence)

        if result.numero:
            print("\nNumero: %s" % result.numero)
        if result.nombres:
            print("Nombres: %s" % result.nombres)
        if result.apellidos:
            print("Apellidos: %s" % result.apellidos)
        if result.fecha_nacimiento:
            print("Nacimiento: %s" % result.fecha_nacimiento)
        if result.fecha_expiracion:
            print("Expiracion: %s" % result.fecha_expiracion)
        if result.sexo:
            print("Sexo: %s" % result.sexo)
        if result.lugar_nacimiento:
            print("Lugar: %s" % result.lugar_nacimiento)

        if result.field_confidence:
            print("\nConfianza por campo:")
            for field, conf in result.field_confidence.items():
                print("  - %s: %.2f" % (field, conf))

        if result.errors:
            print("\nErrores:")
            for err in result.errors:
                print("  - %s" % err)

        print("\n" + sep)
        print("JSON COMPLETO:")
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
        print(sep + "\n")

        if not result.is_complete:
            print("Faltantes: %s" % ", ".join(result.missing_fields))
            if doc_input.missing_back_warning:
                print("Advertencia: %s" % doc_input.missing_back_warning)

        sys.exit(0 if result.is_complete else 1)

    except Exception as e:
        logger.error("Error: %s", str(e), exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
