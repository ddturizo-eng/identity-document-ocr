"""
parser_factory.py

Fábrica de parsers que selecciona el parser adecuado
según el tipo de documento.

Principio: DIP  — el pipeline usa esta abstracción,
                   no instancia parsers concretos directamente.
Principio: OCP  — agregar nuevo parser = registrar en el dict,
                   no modificar el pipeline.
"""

from typing import Optional, Type

from ocr.models.document_result import DocumentType
from ocr.parsers.base_parser import BaseParser

# Importar parsers concretos
from ocr.parsers.cedula_digital_parser import CedulaDigitalParser
from ocr.parsers.cedula_amarilla_parser import CedulaAmarillaParser
from ocr.parsers.tarjeta_identidad_parser import TarjetaIdentidadParser


class ParserFactory:
    """
    Fábrica que mapea DocumentType → Parser concreto.

    Uso:
        parser = ParserFactory.get_parser(DocumentType.CEDULA_DIGITAL)
        result = parser.parse(ocr_result)
    """

    # Registro de parsers disponibles
    _registry: dict[DocumentType, Type[BaseParser]] = {
        DocumentType.CEDULA_DIGITAL: CedulaDigitalParser,
        DocumentType.CEDULA_AMARILLA: CedulaAmarillaParser,
        DocumentType.TARJETA_IDENTIDAD: TarjetaIdentidadParser,
    }

    @classmethod
    def get_parser(cls, doc_type: DocumentType) -> Optional[BaseParser]:
        """
        Retorna una instancia del parser para el tipo de documento.

        Args:
            doc_type: Tipo de documento a procesar.

        Returns:
            Instancia de BaseParser, o None si no hay parser registrado.

        Ejemplo:
            parser = ParserFactory.get_parser(DocumentType.CEDULA_DIGITAL)
            # parser es una instancia de CedulaDigitalParser
        """
        parser_class = cls._registry.get(doc_type)

        if parser_class is None:
            return None

        return parser_class()

    @classmethod
    def register_parser(
        cls,
        doc_type: DocumentType,
        parser_class: Type[BaseParser],
    ) -> None:
        """
        Registra un nuevo parser en la fábrica.

        Útil para extender el sistema con nuevos tipos de documentos
        sin modificar el código del pipeline.

        Args:
            doc_type: Tipo de documento.
            parser_class: Clase del parser (debe heredar de BaseParser).

        Ejemplo:
            ParserFactory.register_parser(
                DocumentType.CARNET_ESTUDIANTIL,
                CarnetEstudiantilParser
            )
        """
        cls._registry[doc_type] = parser_class

    @classmethod
    def get_available_types(cls) -> list[DocumentType]:
        """
        Retorna la lista de tipos de documento con parser disponible.

        Returns:
            Lista de DocumentType soportados.
        """
        return list(cls._registry.keys())

    @classmethod
    def has_parser(cls, doc_type: DocumentType) -> bool:
        """
        Verifica si existe un parser para el tipo de documento.

        Args:
            doc_type: Tipo de documento a verificar.

        Returns:
            True si hay un parser registrado para ese tipo.
        """
        return doc_type in cls._registry
