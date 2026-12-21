"""Esquemas de entrada del flujo de tareas de picking."""

from decimal import Decimal

from rest_framework import serializers


class PlanificarTareaSerializer(serializers.Serializer):
    orden_id = serializers.UUIDField()
    operario_id = serializers.UUIDField()


class PlanificarLoteSerializer(serializers.Serializer):
    orden_ids = serializers.ListField(child=serializers.UUIDField(), min_length=2, max_length=30)
    operario_id = serializers.UUIDField()

    def validate_orden_ids(self, value):
        if len(set(value)) != len(value):
            raise serializers.ValidationError("No repitas órdenes dentro del mismo lote.")
        return tuple(value)


class AsignacionZonaSerializer(serializers.Serializer):
    zona_id = serializers.UUIDField()
    operario_id = serializers.UUIDField()


class PlanificarLoteZonalSerializer(serializers.Serializer):
    orden_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=30)
    asignaciones = AsignacionZonaSerializer(many=True, min_length=1, max_length=30)

    def validate_orden_ids(self, value):
        if len(set(value)) != len(value):
            raise serializers.ValidationError("No repitas órdenes dentro del lote.")
        return tuple(value)

    def validate_asignaciones(self, value):
        if len({item["zona_id"] for item in value}) != len(value):
            raise serializers.ValidationError("No repitas zonas.")
        if len({item["operario_id"] for item in value}) != len(value):
            raise serializers.ValidationError("Asigna un operario diferente a cada zona.")
        from apps.picking.dtos import AsignacionZonaDTO
        return tuple(AsignacionZonaDTO(**item) for item in value)


class ReasignarTareaSerializer(serializers.Serializer):
    operario_id = serializers.UUIDField()


class ConfirmarLineaPickingSerializer(serializers.Serializer):
    cantidad_real = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0"))
    observacion = serializers.CharField(required=False, allow_blank=True, default="")
