"""Esquemas HTTP de órdenes y clientes."""

from decimal import Decimal

from rest_framework import serializers


class CrearClienteSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=40)
    nombre = serializers.CharField(max_length=180)
    correo = serializers.EmailField(max_length=180, required=False, allow_blank=True, default="")
    telefono = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")


class LineaOrdenEntradaSerializer(serializers.Serializer):
    producto_id = serializers.UUIDField()
    cantidad = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=Decimal("0.001")
    )


class CrearOrdenSerializer(serializers.Serializer):
    numero = serializers.CharField(max_length=40)
    cliente_id = serializers.UUIDField()
    almacen_id = serializers.UUIDField()
    fecha_solicitud = serializers.DateField()
    fecha_requerida = serializers.DateField()
    prioridad = serializers.ChoiceField(
        choices=("BAJA", "NORMAL", "ALTA", "URGENTE"), default="NORMAL"
    )
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")
    lineas = LineaOrdenEntradaSerializer(many=True, allow_empty=False)

    def validate(self, attrs):
        if attrs["fecha_requerida"] < attrs["fecha_solicitud"]:
            raise serializers.ValidationError(
                {"fecha_requerida": "Debe ser igual o posterior a la fecha de solicitud."}
            )
        ids = [linea["producto_id"] for linea in attrs["lineas"]]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError(
                {"lineas": "Cada producto debe aparecer una sola vez en la orden."}
            )
        return attrs


class LineaOrdenSalidaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    producto_id = serializers.UUIDField()
    sku = serializers.CharField()
    producto_nombre = serializers.CharField()
    cantidad_solicitada = serializers.DecimalField(max_digits=14, decimal_places=3)
    cantidad_disponible = serializers.DecimalField(max_digits=14, decimal_places=3)
    cantidad_atendida = serializers.DecimalField(max_digits=14, decimal_places=3)


class OrdenSalidaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    numero = serializers.CharField()
    cliente_id = serializers.UUIDField()
    cliente_codigo = serializers.CharField()
    cliente_nombre = serializers.CharField()
    almacen_id = serializers.UUIDField()
    almacen_codigo = serializers.CharField()
    prioridad = serializers.CharField()
    estado = serializers.CharField()
    fecha_solicitud = serializers.DateField()
    fecha_requerida = serializers.DateField()
    observaciones = serializers.CharField()
    lineas = LineaOrdenSalidaSerializer(many=True)
