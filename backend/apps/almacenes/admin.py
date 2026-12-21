"""Registro de almacenes, pasillos y ubicaciones en Django Admin."""

from django.contrib import admin

from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    PasilloORM,
    UbicacionORM,
)


@admin.register(AlmacenORM)
class AlmacenAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "num_pasillos", "num_niveles", "activo", "eliminado")
    list_filter = ("activo", "eliminado")
    search_fields = ("codigo", "nombre", "direccion", "responsable")
    readonly_fields = ("id", "creado_en", "actualizado_en")


@admin.register(PasilloORM)
class PasilloAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "almacen", "orden_secuencia", "activo", "eliminado")
    list_filter = ("almacen", "activo", "eliminado")
    search_fields = ("codigo", "nombre", "almacen__codigo")
    readonly_fields = ("id", "creado_en", "actualizado_en")


@admin.register(UbicacionORM)
class UbicacionAdmin(admin.ModelAdmin):
    list_display = ("codigo_ubicacion", "almacen", "pasillo", "estante", "nivel", "activo")
    list_filter = ("almacen", "pasillo", "nivel", "activo", "eliminado")
    search_fields = ("codigo_ubicacion", "estante", "almacen__codigo", "pasillo__codigo")
    readonly_fields = ("id", "creado_en", "actualizado_en")
