"""Serializadores OpenAPI para almacenes, pasillos y ubicaciones."""

from rest_framework import serializers


class AlmacenRespuestaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    codigo = serializers.CharField()
    nombre = serializers.CharField()
    descripcion = serializers.CharField()
    direccion = serializers.CharField()
    responsable = serializers.CharField()
    observaciones = serializers.CharField()
    num_pasillos = serializers.IntegerField()
    num_niveles = serializers.IntegerField()
    activo = serializers.BooleanField()
    total_pasillos = serializers.IntegerField()
    total_ubicaciones = serializers.IntegerField()
    creado_en = serializers.CharField()
    actualizado_en = serializers.CharField()
    creado_por_id = serializers.UUIDField(allow_null=True)


class ListadoAlmacenesPaginadoSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pagina = serializers.IntegerField()
    tamano_pagina = serializers.IntegerField()
    total_paginas = serializers.IntegerField()
    resultados = AlmacenRespuestaSerializer(many=True)


class CrearAlmacenRequestSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120)
    codigo = serializers.CharField(max_length=30)
    descripcion = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    direccion = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    responsable = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    num_pasillos = serializers.IntegerField(min_value=1, max_value=1000)
    num_niveles = serializers.IntegerField(min_value=1, max_value=99)
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarAlmacenRequestSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=120, required=False)
    codigo = serializers.CharField(max_length=30, required=False)
    descripcion = serializers.CharField(max_length=500, required=False, allow_blank=True)
    direccion = serializers.CharField(max_length=255, required=False, allow_blank=True)
    responsable = serializers.CharField(max_length=120, required=False, allow_blank=True)
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True)
    num_pasillos = serializers.IntegerField(min_value=1, max_value=1000, required=False)
    num_niveles = serializers.IntegerField(min_value=1, max_value=99, required=False)


class PasilloRespuestaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    almacen_id = serializers.UUIDField()
    almacen_codigo = serializers.CharField()
    codigo = serializers.CharField()
    nombre = serializers.CharField()
    orden_secuencia = serializers.IntegerField()
    activo = serializers.BooleanField()
    total_ubicaciones = serializers.IntegerField()
    creado_en = serializers.CharField()
    actualizado_en = serializers.CharField()


class CrearPasilloRequestSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=20)
    nombre = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    orden_secuencia = serializers.IntegerField(min_value=1, max_value=9999, required=False, default=1)
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarPasilloRequestSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=20, required=False)
    nombre = serializers.CharField(max_length=120, required=False, allow_blank=True)
    orden_secuencia = serializers.IntegerField(min_value=1, max_value=9999, required=False)


class UbicacionRespuestaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    almacen_id = serializers.UUIDField()
    almacen_codigo = serializers.CharField()
    pasillo_id = serializers.UUIDField()
    pasillo_codigo = serializers.CharField()
    estante = serializers.CharField()
    nivel = serializers.IntegerField()
    codigo_ubicacion = serializers.CharField()
    activo = serializers.BooleanField()
    estado_inventario = serializers.CharField()
    zona_id = serializers.UUIDField(allow_null=True, required=False)
    zona_codigo = serializers.CharField(allow_null=True, required=False)
    creado_en = serializers.CharField()
    actualizado_en = serializers.CharField()
    creado_por_id = serializers.UUIDField(allow_null=True)


class ListadoUbicacionesPaginadoSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pagina = serializers.IntegerField()
    tamano_pagina = serializers.IntegerField()
    total_paginas = serializers.IntegerField()
    resultados = UbicacionRespuestaSerializer(many=True)


class CrearUbicacionRequestSerializer(serializers.Serializer):
    almacen_id = serializers.UUIDField()
    pasillo_id = serializers.UUIDField()
    estante = serializers.CharField(max_length=20)
    nivel = serializers.IntegerField(min_value=1, max_value=99)
    codigo_ubicacion = serializers.CharField(
        max_length=80,
        required=False,
        allow_blank=True,
        help_text="Opcional. Si se omite se genera como ALM01-P01-E01-N01.",
    )
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarUbicacionRequestSerializer(serializers.Serializer):
    pasillo_id = serializers.UUIDField(required=False)
    estante = serializers.CharField(max_length=20, required=False)
    nivel = serializers.IntegerField(min_value=1, max_value=99, required=False)
    codigo_ubicacion = serializers.CharField(max_length=80, required=False)


class DistribucionPasilloSerializer(serializers.Serializer):
    pasillo_id = serializers.UUIDField()
    codigo = serializers.CharField()
    nombre = serializers.CharField()
    orden_secuencia = serializers.IntegerField()
    activo = serializers.BooleanField()
    ubicaciones_total = serializers.IntegerField()
    ubicaciones_activas = serializers.IntegerField()
    estantes_distintos = serializers.IntegerField()


class ResumenAlmacenSerializer(serializers.Serializer):
    almacen = AlmacenRespuestaSerializer()
    pasillos_total = serializers.IntegerField()
    pasillos_activos = serializers.IntegerField()
    ubicaciones_total = serializers.IntegerField()
    ubicaciones_activas = serializers.IntegerField()
    ubicaciones_inactivas = serializers.IntegerField()
    estantes = serializers.ListField(child=serializers.CharField())
    niveles = serializers.ListField(child=serializers.IntegerField())
    distribucion_pasillos = DistribucionPasilloSerializer(many=True)
    estado_inventario = serializers.CharField()
