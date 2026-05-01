"""
cedula_digital_parser.py

Parser para Cédula de Ciudadanía Digital (Azul 2023+).

Responsabilidad única: extraer campos de la cédula azul
usando el texto OCR y patrones específicos de este diseño.

Principio: SRP  — solo parsea cédula digital, no otros documentos.
Principio: OCP  — extensible sin modificar la clase base.
"""

import re
import logging

from typing import Optional

from .base_parser import BaseParser
from ocr.models.document_result import DocumentResult, DocumentType, ExtractionStatus
from ocr.models.ocr_result import OcrResult

logger = logging.getLogger(__name__)


class CedulaDigitalParser(BaseParser):
    """
    Parser para la Cédula de Ciudadanía Digital (Diseño Azul 2023+).

    Campos que extrae:
        - Número de documento (NUIP)
        - Nombres completos
        - Apellidos completos
        - Fecha de nacimiento
        - Fecha de expedición / vigencia
        - Fecha de expiración

    El diseño azul tiene etiquetas claras como "Nombres:", "Apellidos:",
    "NUIP:", etc., lo que facilita la extracción.
    """

    @property
    def document_type(self) -> DocumentType:
        return DocumentType.CEDULA_DIGITAL

    def parse(self, ocr_result: OcrResult) -> DocumentResult:
        """
        Extrae campos de la cédula digital desde el resultado OCR.

        Args:
            ocr_result: Resultado del motor OCR.

        Returns:
            DocumentResult con campos extraídos y normalizados.
        """
        if not ocr_result.is_usable:
            logger.warning(
                "OCR result no usable para cédula digital: status=%s",
                ocr_result.status.value,
            )
            return self._build_failed_result(ocr_result.raw_text)

        text = ocr_result.raw_text
        field_confidence = {}
        errors = []

        # 1. Extraer número NUIP
        numero = self._extract_nuip(text)
        if numero:
            field_confidence["numero"] = ocr_result.confidence
        else:
            errors.append("No se pudo extraer el número de documento (NUIP)")

        # 2. Extraer nombres
        nombres = self._extract_nombres(text)
        if nombres:
            field_confidence["nombres"] = ocr_result.confidence
        else:
            errors.append("No se pudieron extraer los nombres")

        # 3. Extraer apellidos
        apellidos = self._extract_apellidos(text)
        if apellidos:
            field_confidence["apellidos"] = ocr_result.confidence
        else:
            errors.append("No se pudieron extraer los apellidos")

        # 4. Extraer fecha de nacimiento
        fecha_nacimiento = self._extract_fecha_nacimiento(text)
        if fecha_nacimiento:
            field_confidence["fecha_nacimiento"] = ocr_result.confidence
        else:
            # No es crítico para cédula digital
            logger.info("No se encontró fecha de nacimiento en cédula digital")

        # 5. Extraer fecha de expiración
        fecha_expiracion = self._extract_fecha_expiracion(text)
        if fecha_expiracion:
            field_confidence["fecha_expiracion"] = ocr_result.confidence

        # 6. Detectar sexo (si está presente en el texto)
        sexo = self._extract_sexo(text)
        if sexo:
            field_confidence["sexo"] = ocr_result.confidence

        # Construir resultado
        result = self._build_result(
            numero=numero,
            nombres=nombres,
            apellidos=apellidos,
            fecha_nacimiento=fecha_nacimiento,
            fecha_expiracion=fecha_expiracion,
            sexo=sexo,
            field_confidence=field_confidence,
            raw_text=text,
            errors=errors,
        )

        logger.info(
            "Cédula digital parseada: numero=%s, nombres=%s, estado=%s",
            numero,
            nombres,
            result.status.value,
        )

        return result

    # -------------------------------------------------------------------------
    # Métodos de extracción específicos para cédula digital
    # -------------------------------------------------------------------------

    def _extract_nombres(self, text: str) -> Optional[str]:
        """
        Extrae los nombres de la cédula digital.

        Busca la etiqueta "Nombres:" o "Nombre:" y toma el valor.

        Args:
            text: Texto del OCR.

        Returns:
            Nombres en mayúscula, o None.
        """
        # Buscar por etiqueta directa
        nombres = self._find_after_label(text, "Nombres")
        if nombres and self._is_uppercase_text(nombres):
            return nombres.upper()

        # Fallback: buscar en líneas que sean mayúsculas puras
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines:
            if (
                self._is_uppercase_text(line)
                and " " in line
                and not any(
                    kw in line.lower() for kw in ["apellido", "república", "identidad"]
                )
            ):
                # Verificar que no sea el número ni apellidos ya encontrados
                if not re.search(r"\d", line):
                    return line.upper()

        return None

    def _extract_apellidos(self, text: str) -> Optional[str]:
        """
        Extrae los apellidos de la cédula digital.

        Args:
            text: Texto del OCR.

        Returns:
            Apellidos en mayúscula, o None.
        """
        # Buscar por etiqueta directa
        apellidos = self._find_after_label(text, "Apellidos")
        if apellidos and self._is_uppercase_text(apellidos):
            # Verificar que no sea el número NUIP confundido
            if not apellidos.startswith("NUP") and not any(
                c.isdigit() for c in apellidos
            ):
                return apellidos.upper()

        # Fallback: buscar patrón de apellidos (2 palabras en mayúsculas)
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for i, line in enumerate(lines):
            if "apellido" in line.lower():
                # Buscar en las siguientes líneas
                for j in range(i + 1, min(i + 3, len(lines))):
                    candidate = lines[j]
                    # Debe tener 2+ palabras, ser mayúsculas, no tener dígitos
                    if (
                        self._is_uppercase_text(candidate)
                        and " " in candidate
                        and not any(c.isdigit() for c in candidate)
                        and not candidate.startswith("NUP")
                    ):
                        return candidate.upper()

        return None

    def _extract_fecha_nacimiento(self, text: str) -> Optional[str]:
        """
        Extrae la fecha de nacimiento.

        Args:
            text: Texto del OCR.

        Returns:
            Fecha en YYYY-MM-DD, o None.
        """
        # Buscar por etiqueta
        if "nacimiento" in text.lower():
            # Buscar fecha en las siguientes líneas
            lines = text.split("\n")
            for i, line in enumerate(lines):
                if "nacimiento" in line.lower():
                    for j in range(i + 1, min(i + 3, len(lines))):
                        date = self._extract_date(lines[j])
                        if date:
                            return date

        # Fallback: buscar cualquier fecha en el texto
        return self._extract_date(text)

    def _extract_fecha_expiracion(self, text: str) -> Optional[str]:
        """
        Extrae la fecha de expiración o vigencia.

        Args:
            text: Texto del OCR.

        Returns:
            Fecha en YYYY-MM-DD, o None.
        """
        keywords = ["expiración", "expiracion", "vigencia", "vence"]

        for keyword in keywords:
            if keyword in text.lower():
                lines = text.split("\n")
                for i, line in enumerate(lines):
                    if keyword in line.lower():
                        for j in range(i + 1, min(i + 3, len(lines))):
                            date = self._extract_date(lines[j])
                            if date:
                                return date

        return None

    def _extract_sexo(self, text: str) -> Optional[str]:
        """
        Extrae el sexo (M/F) si está presente.

        En cédula digital puede venir como "Sexo: M" o similar.

        Args:
            text: Texto del OCR.

        Returns:
            'M' o 'F', o None.
        """
        # Buscar patrón "Sexo: X"
        match = re.search(r"sexo[\s:]*([MF])", text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        # Buscar letra aislada M o F
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines:
            if line.upper() in ("M", "F"):
                return line.upper()

        return None

    def _build_failed_result(self, raw_text: str) -> "DocumentResult":
        """
        Construye un DocumentResult de fallo.

        Args:
            raw_text: Texto crudo del OCR.

        Returns:
            DocumentResult con estado FAILED.
        """
        return DocumentResult(
            document_type=self.document_type,
            status=ExtractionStatus.FAILED,
            raw_ocr_text=raw_text,
            errors=["No se pudo extraer información útil de la cédula digital"],
        )
