"""
cedula_amarilla_parser.py

Parser para Cédula de Ciudadanía Amarilla (Clásica).

Responsabilidad única: extraer campos de la cédula amarilla
usando el texto OCR y patrones específicos de este diseño clásico.

Principio: SRP  — solo parsea cédula amarilla, no otros documentos.
Principio: OCP  — extensible sin modificar la clase base.
"""

import re
import logging

from typing import Optional

from .base_parser import BaseParser
from ocr.models.document_result import DocumentResult, DocumentType, ExtractionStatus
from ocr.models.ocr_result import OcrResult

logger = logging.getLogger(__name__)


class CedulaAmarillaParser(BaseParser):
    """
    Parser para la Cédula de Ciudadanía Amarilla (Diseño Clásico).

    Campos que extrae de la cara FRONTAL:
        - Número de documento
        - Nombres completos
        - Apellidos completos
        - Fecha de expedición / vigencia
        - Fecha de expiración

    Campos que extrae de la cara TRASERA (si está disponible):
        - Fecha de nacimiento
        - Sexo
        - Lugar de nacimiento

    Nota: Este documento requiere imagen trasera para extracción completa
    (fecha nacimiento, sexo, lugar nacimiento).
    """

    @property
    def document_type(self) -> DocumentType:
        return DocumentType.CEDULA_AMARILLA

    def parse(self, ocr_result: OcrResult) -> DocumentResult:
        """
        Extrae campos de la cédula amarilla desde el resultado OCR.

        Args:
            ocr_result: Resultado del motor OCR.

        Returns:
            DocumentResult con campos extraídos y normalizados.
        """
        if not ocr_result.is_usable:
            logger.warning(
                "OCR result no usable para cédula amarilla: status=%s",
                ocr_result.status.value,
            )
            return self._build_failed_result(ocr_result.raw_text)

        text = ocr_result.raw_text
        field_confidence = {}
        errors = []

        # 1. Extraer número de documento
        numero = self._extract_numero(text)
        if numero:
            field_confidence["numero"] = ocr_result.confidence
        else:
            errors.append("No se pudo extraer el número de documento")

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

        # 4. Extraer fecha de nacimiento (generalmente en trasera)
        fecha_nacimiento = self._extract_fecha_nacimiento(text)
        if fecha_nacimiento:
            field_confidence["fecha_nacimiento"] = ocr_result.confidence

        # 5. Extraer fecha de expedición
        fecha_expedicion = self._extract_fecha_expedicion(text)
        if fecha_expedicion:
            field_confidence["fecha_expedicion"] = ocr_result.confidence

        # 6. Extraer fecha de expiración
        fecha_expiracion = self._extract_fecha_expiracion(text)
        if fecha_expiracion:
            field_confidence["fecha_expiracion"] = ocr_result.confidence

        # 7. Extraer sexo (generalmente en trasera)
        sexo = self._extract_sexo(text)
        if sexo:
            field_confidence["sexo"] = ocr_result.confidence

        # 8. Extraer lugar de nacimiento (generalmente en trasera)
        lugar_nacimiento = self._extract_lugar_nacimiento(text)
        if lugar_nacimiento:
            field_confidence["lugar_nacimiento"] = ocr_result.confidence

        # Construir resultado
        result = self._build_result(
            numero=numero,
            nombres=nombres,
            apellidos=apellidos,
            fecha_nacimiento=fecha_nacimiento,
            fecha_expiracion=fecha_expiracion,
            sexo=sexo,
            lugar_nacimiento=lugar_nacimiento,
            field_confidence=field_confidence,
            raw_text=text,
            errors=errors,
        )

        logger.info(
            "Cédula amarilla parseada: numero=%s, nombres=%s, estado=%s",
            numero,
            nombres,
            result.status.value,
        )

        return result

    # -------------------------------------------------------------------------
    # Métodos de extracción específicos para cédula amarilla
    # -------------------------------------------------------------------------

    def _extract_numero(self, text: str) -> Optional[str]:
        """
        Extrae el número de la cédula amarilla.

        En la cédula amarilla, el número puede aparecer solo o
        con etiquetas como "C.C." o "Cédula".

        Args:
            text: Texto del OCR.

        Returns:
            Número limpio (solo dígitos), o None.
        """
        # Intentar primero con patrón NUIP
        numero = self._extract_nuip(text)
        if numero:
            return numero

        # Buscar patrón de cédula: números con puntos o espacios
        # Formato típico: XX.XXX.XXX o X.XXX.XXX
        lines = [l.strip() for l in text.split("\n") if l.strip()]

        for line in lines:
            # Buscar números que parezcan cédula (7-10 dígitos)
            clean_line = re.sub(r"[^\d]", "", line)
            if clean_line.isdigit() and 7 <= len(clean_line) <= 10:
                # Verificar que no sea una fecha
                if not re.search(r"(19|20)\d{2}", clean_line):
                    return clean_line

        return None

    def _extract_nombres(self, text: str) -> Optional[str]:
        """
        Extrae los nombres de la cédula amarilla.

        Args:
            text: Texto del OCR.

        Returns:
            Nombres en mayúscula, o None.
        """
        # Buscar por etiqueta (puede variar en amarilla)
        for label in ["Nombres", "Nombre", "NOMBRES", "NOMBRE"]:
            nombres = self._find_after_label(text, label, case_sensitive=False)
            if nombres and self._is_uppercase_text(nombres):
                return nombres.upper()

        # Fallback: buscar en líneas mayúsculas
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for i, line in enumerate(lines):
            if (
                self._is_uppercase_text(line)
                and " " in line
                and not re.search(r"\d", line)
            ):
                # Verificar que no sea apellidos ya encontrados
                apellidos_check = self._extract_apellidos(text)
                if not apellidos_check or apellidos_check.upper() not in line.upper():
                    return line.upper()

        return None

    def _extract_apellidos(self, text: str) -> Optional[str]:
        """
        Extrae los apellidos de la cédula amarilla.

        Args:
            text: Texto del OCR.

        Returns:
            Apellidos en mayúscula, o None.
        """
        # Buscar por etiqueta
        for label in ["Apellidos", "Apellido", "APELLIDOS", "APELLIDO"]:
            apellidos = self._find_after_label(text, label, case_sensitive=False)
            if apellidos and self._is_uppercase_text(apellidos):
                return apellidos.upper()

        # Fallback: buscar patrón de 2 palabras en mayúsculas
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines:
            if (
                self._is_uppercase_text(line)
                and " " in line
                and not re.search(r"\d", line)
            ):
                # Si tiene 2 palabras, probablemente son apellidos
                words = line.split()
                if len(words) >= 2 and all(w.isalpha() for w in words[:2]):
                    return line.upper()

        return None

    def _extract_fecha_nacimiento(self, text: str) -> Optional[str]:
        """
        Extrae la fecha de nacimiento.

        En cédula amarilla suele estar en la trasera.

        Args:
            text: Texto del OCR.

        Returns:
            Fecha en YYYY-MM-DD, o None.
        """
        # Buscar por etiquetas comunes
        keywords = ["nacimiento", "nacio", "birth"]

        for keyword in keywords:
            if keyword in text.lower():
                lines = text.split("\n")
                for i, line in enumerate(lines):
                    if keyword in line.lower():
                        for j in range(i + 1, min(i + 3, len(lines))):
                            date = self._extract_date(lines[j])
                            if date:
                                return date

        # Fallback: buscar cualquier fecha en el texto
        return self._extract_date(text)

    def _extract_fecha_expedicion(self, text: str) -> Optional[str]:
        """
        Extrae la fecha de expedición.

        Args:
            text: Texto del OCR.

        Returns:
            Fecha en YYYY-MM-DD, o None.
        """
        keywords = ["expedición", "expedicion", "expide"]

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
        Extrae el sexo (M/F).

        Args:
            text: Texto del OCR.

        Returns:
            'M' o 'F', o None.
        """
        # Buscar por etiqueta
        match = re.search(r"sexo[\s:]*([MF])", text, re.IGNORECASE)
        if match:
            return match.group(1).upper()

        # Buscar letra aislada
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines:
            cleaned = line.upper().strip()
            if cleaned in ("M", "F"):
                return cleaned

        return None

    def _extract_lugar_nacimiento(self, text: str) -> Optional[str]:
        """
        Extrae el lugar de nacimiento.

        Args:
            text: Texto del OCR.

        Returns:
            Lugar de nacimiento, o None.
        """
        # Buscar por etiqueta
        keywords = ["lugar", "nacimiento", "ciudad"]

        for keyword in keywords:
            resultado = self._find_after_label(text, keyword, case_sensitive=False)
            if resultado and len(resultado) > 3:
                return self._clean_text(resultado)

        return None

    def _build_failed_result(self, raw_text: str) -> DocumentResult:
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
            errors=["No se pudo extraer información útil de la cédula amarilla"],
        )
