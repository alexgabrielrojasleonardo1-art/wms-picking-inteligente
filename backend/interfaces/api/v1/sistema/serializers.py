"""Serializadores de contrato OpenAPI para endpoints del sistema."""

from rest_framework import serializers


class DependenciaSaludSerializer(serializers.Serializer):
    nombre = serializers.CharField()
    estado = serializers.ChoiceField(choices=["operativo", "degradado", "no_disponible"])
    critico = serializers.BooleanField()
    detalle = serializers.CharField()


class SaludSistemaSerializer(serializers.Serializer):
    aplicacion = serializers.CharField()
    version = serializers.CharField()
    entorno = serializers.CharField()
    estado = serializers.ChoiceField(choices=["operativo", "degradado", "no_disponible"])
    marca_tiempo = serializers.CharField()
    dependencias = DependenciaSaludSerializer(many=True)


class ModuloSistemaSerializer(serializers.Serializer):
    clave = serializers.CharField()
    nombre = serializers.CharField()
    descripcion = serializers.CharField()
    estado_implementacion = serializers.CharField()
    ruta_api = serializers.CharField()
    ruta_frontend = serializers.CharField()


class CatalogoModulosResponseSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    modulos = ModuloSistemaSerializer(many=True)
