"""
ocr_pipeline.py

Orquestador principal del sistema OCR.

Principio: Controller (GRASP) — único punto que conoce el flujo completo.
Principio: DIP  — depende de abstracciones (BaseCapture, BasePreprocessor,
                   BaseEngine, BaseParser), no de implementaciones concretas.
Principio: SRP  — solo orquesta, no hace OCR ni parsing directamente.
"""

import logging
from typing import Optional

from ocr.models.document_input import DocumentInput, DocumentHint
from ocr.models.document_result import DocumentResult, DocumentType, ExtractionStatus
from ocr.models.ocr_result import OcrResult

from ocr.capture.base_capture import BaseCapture
from ocr.preprocessing.base_preprocessor import BasePreprocessor
from ocr.engines.base_engine import BaseEngine
from ocr.parsers.base_parser import BaseParser
from ocr.parsers.parser_factory import ParserFactory

logger = logging.getLogger(__name__)


class OcrPipeline:
    """
    Pipeline que coordina todo el flujo OCR.

    Flujo completo:
        1. Recibir DocumentInput (front + opcional back)
        2. Preprocesar imagen frontal
        3. Extraer texto con OCR engine
        4. Seleccionar parser según document_type
        5. Parsear campos del documento
        6. Si requiere trasera: repetir 2-3 para back
        7. Combinar resultados (si aplica)
        8. Retornar DocumentResult final

    Nota: Usa inyección de dependencias en el constructor
    (Dependency Injection) para cumplir con DIP.
    """

    def __init__(
        self,
        capture: Optional[BaseCapture] = None,
        preprocessor: Optional[BasePreprocessor] = None,
        engine: Optional[BaseEngine] = None,
        parser_factory: Optional[type] = None,
    ):
        """
        Args:
            capture: Fuente de captura (cámara/archivo). Opcional si se usa DocumentInput.
            preprocessor: Preprocesador de imágenes.
            engine: Motor OCR a usar.
            parser_factory: Clase factory para obtener parsers (default: ParserFactory).
        """
        self._capture = capture
        self._preprocessor = preprocessor
        self._engine = engine
        self._parser_factory = parser_factory or ParserFactory

        self._validate_dependencies()

    # -------------------------------------------------------------------------
    # Interfaz pública
    # -------------------------------------------------------------------------

    def process(self, doc_input: DocumentInput) -> DocumentResult:
        """
        Procesa un documento completo y retorna campos estructurados.

        Args:
            doc_input: Entrada con imagen(es) y metadata del documento.

        Returns:
            DocumentResult con campos extraídos y normalizados.

        Raises:
            ValueError: Si faltan dependencias o el input es inválido.
        """
        self._validate_input(doc_input)

        logger.info(
            "Iniciando procesamiento: tipo=%s, caras=%s",
            doc_input.document_hint.value,
            "frontal+trasera" if doc_input.has_back else "solo frontal",
        )

        # Determinar tipo de documento
        doc_type = self._resolve_document_type(doc_input)

        # Procesar cara frontal
        logger.info("Procesando cara frontal...")
        front_result = self._process_side(
            doc_input.front, doc_type, side_name="frontal"
        )

        # Si requiere trasera, procesar cara posterior
        back_result = None
        if doc_input.requires_back and doc_input.has_back:
            logger.info("Procesando cara trasera...")
            back_result = self._process_side(
                doc_input.back, doc_type, side_name="trasera"
            )

        # Combinar resultados si hay cara trasera
        final_result = self._combine_results(front_result, back_result)

        logger.info(
            "Procesamiento completado: estado=%s, confianza=%.2f",
            final_result.status.value,
            final_result.overall_confidence,
        )

        return final_result

    def process_image_bytes(
        self,
        image_bytes: bytes,
        doc_type: DocumentType,
        side: str = "front",
    ) -> DocumentResult:
        """
        Procesa una sola imagen desde bytes.

        Útil para casos donde ya tienes los bytes de la imagen
        y no necesitas el flujo completo de DocumentInput.

        Args:
            image_bytes: Bytes de la imagen JPEG/PNG.
            doc_type: Tipo de documento.
            side: "front" o "back".

        Returns:
            DocumentResult con campos extraídos.
        """
        if not self._preprocessor or not self._engine:
            raise ValueError("Pipeline requiere preprocessor y engine configurados.")

        # Preprocesar
        processed_image = self._preprocessor.process(image_bytes)

        # OCR
        ocr_result = self._engine.extract(processed_image)

        if not ocr_result.is_usable:
            return DocumentResult(
                document_type=doc_type,
                status=ExtractionStatus.FAILED,
                errors=[f"OCR falló: {ocr_result.error_msg or 'sin texto útil'}"],
            )

        # Parsear
        parser = self._parser_factory.get_parser(doc_type)
        if not parser:
            return DocumentResult(
                document_type=doc_type,
                status=ExtractionStatus.FAILED,
                raw_ocr_text=ocr_result.raw_text,
                errors=[f"No hay parser registrado para: {doc_type.value}"],
            )

        return parser.parse(ocr_result)

    # -------------------------------------------------------------------------
    # Internos
    # -------------------------------------------------------------------------

    def _process_side(
        self,
        captured_image,
        doc_type: DocumentType,
        side_name: str,
    ) -> DocumentResult:
        """
        Procesa una sola cara del documento.

        Args:
            captured_image: CapturedImage con los bytes.
            doc_type: Tipo de documento.
            side_name: Nombre descriptivo ("frontal" / "trasera").

        Returns:
            DocumentResult de esa cara.
        """
        logger.debug("Procesando cara %s: %s", side_name, captured_image)

        # Preprocesar imagen
        if not self._preprocessor:
            raise ValueError("Pipeline requiere preprocessor configurado.")

        processed = self._preprocessor.process(captured_image.data)

        # Extraer texto con OCR
        if not self._engine:
            raise ValueError("Pipeline requiere engine configurado.")

        ocr_result = self._engine.extract(processed)

        if not ocr_result.is_usable:
            logger.warning(
                "OCR no usable en cara %s: %s",
                side_name,
                ocr_result.error_msg or "sin texto",
            )
            return DocumentResult(
                document_type=doc_type,
                status=ExtractionStatus.FAILED,
                raw_ocr_text=ocr_result.raw_text,
                errors=[f"OCR falló en cara {side_name}"],
            )

        # Obtener parser y parsear
        parser = self._parser_factory.get_parser(doc_type)
        if not parser:
            raise ValueError(f"No hay parser registrado para: {doc_type.value}")

        result = parser.parse(ocr_result)

        logger.debug("Cara %s procesada: estado=%s", side_name, result.status.value)

        return result

    def _resolve_document_type(self, doc_input: DocumentInput) -> DocumentType:
        """
        Determina el tipo de documento a procesar.

        Si es AUTO, intenta clasificar (placeholder para futuro classifier).
        Si no, convierte DocumentHint a DocumentType.

        Args:
            doc_input: Entrada del documento.

        Returns:
            DocumentType resuelto.
        """
        if doc_input.document_hint == DocumentHint.AUTO:
            # TODO: Implementar DocumentClassifier en el futuro
            # Por ahora, asumir CEDULA_DIGITAL como default
            logger.info(
                "DocumentHint es AUTO, usando CEDULA_DIGITAL por defecto. "
                "Implementar DocumentClassifier para auto-detección."
            )
            return DocumentType.CEDULA_DIGITAL

        # Mapear DocumentHint → DocumentType
        hint_to_type = {
            DocumentHint.CEDULA_DIGITAL: DocumentType.CEDULA_DIGITAL,
            DocumentHint.CEDULA_AMARILLA: DocumentType.CEDULA_AMARILLA,
            DocumentHint.TARJETA_IDENTIDAD: DocumentType.TARJETA_IDENTIDAD,
            DocumentHint.CARNET_ESTUDIANTIL: DocumentType.CARNET_ESTUDIANTIL,
        }

        return hint_to_type.get(
            doc_input.document_hint,
            DocumentType.CEDULA_DIGITAL,  # Default si no se encuentra mapeo
        )

    def _combine_results(
        self,
        front: DocumentResult,
        back: Optional[DocumentResult],
    ) -> DocumentResult:
        """
        Combina resultados de frontal y trasera.

        Los campos de la trasera (ej. fecha_nacimiento, sexo)
        complementan a los de la frontal.

        Args:
            front: Resultado de la cara frontal.
            back: Resultado de la cara trasera (opcional).

        Returns:
            DocumentResult combinado.
        """
        if back is None:
            return front

        logger.debug("Combinando resultados frontal + trasera...")

        # Usar frontal como base, complementar con trasera
        combined = DocumentResult(
            document_type=front.document_type,
            status=ExtractionStatus.PARTIAL,  # Se re-evaluará
            numero=front.numero,
            nombres=front.nombres,
            apellidos=front.apellidos,
            fecha_nacimiento=front.fecha_nacimiento or back.fecha_nacimiento,
            fecha_expiracion=front.fecha_expiracion or back.fecha_expiracion,
            sexo=front.sexo or back.sexo,
            lugar_nacimiento=front.lugar_nacimiento or back.lugar_nacimiento,
            field_confidence={**front.field_confidence, **back.field_confidence},
            raw_ocr_text=front.raw_ocr_text or back.raw_ocr_text,
            errors=front.errors + back.errors,
        )

        logger.debug(
            "Combinado completado: fecha_nac=%s, sexo=%s",
            combined.fecha_nacimiento,
            combined.sexo,
        )

        return combined

    def _validate_dependencies(self) -> None:
        """
        Valida que las dependencias críticas estén configuradas.

        Nota: capture es opcional (se puede usar DocumentInput directamente).
        """
        if not self._preprocessor:
            logger.warning(
                "Pipeline sin preprocessor. "
                "Configure uno con: pipeline.preprocessor = ImagePreprocessor()"
            )

        if not self._engine:
            logger.warning(
                "Pipeline sin engine. "
                "Configure uno con: pipeline.engine = PaddleEngine()"
            )

    def _validate_input(self, doc_input: DocumentInput) -> None:
        """
        Valida el input antes de procesar.

        Args:
            doc_input: Entrada a validar.

        Raises:
            ValueError: Si el input es inválido.
        """
        if not doc_input.front or not doc_input.front.data:
            raise ValueError("DocumentInput debe tener una cara frontal válida.")

        if doc_input.requires_back and not doc_input.has_back:
            logger.warning(
                "El documento requiere cara trasera pero no se proporcionó. "
                "Algunos campos podrían faltar."
            )
