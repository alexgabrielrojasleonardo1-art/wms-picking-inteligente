"""Serializadores OpenAPI para categorias, productos, lotes, stock y movimientos."""

from decimal import Decimal
from rest_framework import serializers

from dominio.inventario.entidades import EstadoLote, TipoMovimiento


class CrearCategoriaSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    codigo = serializers.CharField(max_length=30)
    descripcion = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarCategoriaSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120, required=False)
    codigo = serializers.CharField(max_length=30, required=False)
    descripcion = serializers.CharField(max_length=500, required=False, allow_blank=True)


class CrearProductoSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=50)
    nombre = serializers.CharField(max_length=180)
    categoria_id = serializers.UUIDField()
    unidad_medida = serializers.CharField(max_length=20, required=False, default="UN")
    peso_kg = serializers.DecimalField(max_digits=10, decimal_places=3, min_value=Decimal("0"), required=False, default=Decimal("0.000"))
    codigo_barras = serializers.CharField(max_length=80, required=False, allow_blank=True, allow_null=True, default=None)
    ubicacion_principal_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    stock_minimo = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0"), required=False, default=Decimal("0.000"))
    requiere_vencimiento = serializers.BooleanField(required=False, default=False)
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarProductoSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=50, required=False)
    nombre = serializers.CharField(max_length=180, required=False)
    categoria_id = serializers.UUIDField(required=False)
    unidad_medida = serializers.CharField(max_length=20, required=False)
    peso_kg = serializers.DecimalField(max_digits=10, decimal_places=3, min_value=Decimal("0"), required=False)
    codigo_barras = serializers.CharField(max_length=80, required=False, allow_blank=True, allow_null=True)
    ubicacion_principal_id = serializers.UUIDField(required=False, allow_null=True)
    stock_minimo = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0"), required=False)
    requiere_vencimiento = serializers.BooleanField(required=False)


class CrearLoteSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    codigo_lote = serializers.CharField(max_length=60)
    fecha_ingreso = serializers.DateField()
    fecha_vencimiento = serializers.DateField(required=False, allow_null=True, default=None)
    estado = serializers.ChoiceField(choices=[e.value for e in EstadoLote], required=False, default=EstadoLote.DISPONIBLE.value)


class ActualizarLoteSerializer(serializers.Serializer):
    fecha_vencimiento = serializers.DateField(required=False, allow_null=True)
    estado = serializers.ChoiceField(choices=[e.value for e in EstadoLote], required=False)


class EntradaInventarioSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    ubicacion_destino_id = serializers.UUIDField()
    lote_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    motivo = serializers.CharField(max_length=255)
    referencia_documental = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    clave_idempotencia = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default=None)


class SalidaInventarioSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    ubicacion_origen_id = serializers.UUIDField()
    lote_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    motivo = serializers.CharField(max_length=255)
    referencia_documental = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    clave_idempotencia = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default=None)


class AjusteInventarioSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    ubicacion_id = serializers.UUIDField()
    lote_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    tipo = serializers.ChoiceField(
        choices=[TipoMovimiento.AJUSTE_POSITIVO.value, TipoMovimiento.AJUSTE_NEGATIVO.value]
    )
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    motivo = serializers.CharField(max_length=255)
    referencia_documental = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    clave_idempotencia = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default=None)


class TrasladoInventarioSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    ubicacion_origen_id = serializers.UUIDField()
    ubicacion_destino_id = serializers.UUIDField()
    lote_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    cantidad = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    motivo = serializers.CharField(max_length=255)
    referencia_documental = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    clave_idempotencia = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default=None)


class LineaRecepcionSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    ubicacion_destino_id = serializers.UUIDField()
    lote_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    codigo_lote_nuevo = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    vencimiento_lote_nuevo = serializers.DateField(required=False, allow_null=True, default=None)
    cantidad_esperada = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    cantidad_recibida = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0"))


class CrearRecepcionSerializer(serializers.Serializer):
    proveedor = serializers.CharField(max_length=180, required=False, allow_blank=True, default="")
    referencia_documental = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    lineas = LineaRecepcionSerializer(many=True, allow_empty=False)
