"""Registro de entidades de inventario en Django Admin."""

from django.contrib import admin

from infraestructura.persistencia.inventario_models import (
    CategoriaORM,
    LoteORM,
    MovimientoInventarioORM,
    ProductoORM,
    StockUbicacionORM,
)


@admin.register(CategoriaORM)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "activo", "creado_en")
    list_filter = ("activo",)
    search_fields = ("codigo", "nombre")


@admin.register(ProductoORM)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("sku", "nombre", "categoria", "unidad_medida", "stock_minimo", "activo")
    list_filter = ("categoria", "activo", "requiere_vencimiento")
    search_fields = ("sku", "nombre", "codigo_barras")


@admin.register(LoteORM)
class LoteAdmin(admin.ModelAdmin):
    list_display = ("codigo_lote", "producto", "fecha_ingreso", "fecha_vencimiento", "estado")
    list_filter = ("estado",)
    search_fields = ("codigo_lote", "producto__sku")


@admin.register(StockUbicacionORM)
class StockUbicacionAdmin(admin.ModelAdmin):
    list_display = (
        "producto",
        "ubicacion",
        "lote",
        "cantidad_disponible",
        "cantidad_reservada",
        "cantidad_bloqueada",
    )
    search_fields = ("producto__sku", "ubicacion__codigo_ubicacion", "lote__codigo_lote")


@admin.register(MovimientoInventarioORM)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = ("fecha", "tipo", "producto", "cantidad", "usuario", "referencia_documental")
    list_filter = ("tipo",)
    search_fields = ("producto__sku", "motivo", "referencia_documental")
    readonly_fields = [f.name for f in MovimientoInventarioORM._meta.fields]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
