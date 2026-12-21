"""Excepciones especificas del dominio de inventario y existencias."""

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    ReglaNegocioError,
    ValidacionDominioError,
)


class ErrorDominioInventario(ErrorDominio):
    """Excepcion base para reglas del dominio de inventario."""

    codigo_por_defecto = "ERROR_INVENTARIO"


class ValidacionInventarioError(ValidacionDominioError):
    """Datos o cantidades invalidas para inventario."""

    codigo_por_defecto = "VALIDACION_INVENTARIO"


class CategoriaNoEncontradaError(EntidadNoEncontradaError):
    codigo_por_defecto = "CATEGORIA_NO_ENCONTRADA"


class ProductoNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "PRODUCTO_NO_ENCONTRADO"


class LoteNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "LOTE_NO_ENCONTRADO"


class StockNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "STOCK_NO_ENCONTRADO"


class MovimientoNoEncontradoError(EntidadNoEncontradaError):
    codigo_por_defecto = "MOVIMIENTO_NO_ENCONTRADO"


class CategoriaDuplicadaError(ConflictoEstadoError):
    codigo_por_defecto = "CATEGORIA_DUPLICADA"


class SkuDuplicadoError(ConflictoEstadoError):
    codigo_por_defecto = "SKU_DUPLICADO"


class LoteDuplicadoError(ConflictoEstadoError):
    codigo_por_defecto = "LOTE_DUPLICADO"


class StockInsuficienteError(ReglaNegocioError):
    codigo_por_defecto = "STOCK_INSUFICIENTE"


class ProductoInactivoError(ReglaNegocioError):
    codigo_por_defecto = "PRODUCTO_INACTIVO"


class UbicacionInactivaError(ReglaNegocioError):
    codigo_por_defecto = "UBICACION_INACTIVA"


class LoteNoOperableError(ReglaNegocioError):
    codigo_por_defecto = "LOTE_NO_OPERABLE"


class RestriccionInventarioError(ReglaNegocioError):
    codigo_por_defecto = "RESTRICCION_INVENTARIO"
