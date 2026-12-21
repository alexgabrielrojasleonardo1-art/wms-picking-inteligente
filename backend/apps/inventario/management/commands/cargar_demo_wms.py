"""Carga idempotente y no destructiva de catálogo y operaciones de demostración WMS."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.inventario.dtos import (
    CrearCategoriaDTO,
    CrearLoteDTO,
    CrearProductoDTO,
    OperacionEntradaDTO,
    OperacionSalidaDTO,
)
from apps.inventario.factoria import (
    construir_categoria_service,
    construir_lote_service,
    construir_movimiento_service,
    construir_producto_service,
)
from apps.inventario.recepciones import ServicioRecepciones
from apps.ordenes.dtos import CrearClienteDTO, CrearLineaOrdenDTO, CrearOrdenDTO
from apps.ordenes.factoria import construir_ordenes_service
from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    UbicacionORM,
    ZonaOperativaORM,
)
from infraestructura.persistencia.inventario_models import (
    CategoriaORM,
    LoteORM,
    MovimientoInventarioORM,
    ProductoORM,
    RecepcionMercanciaORM,
)
from infraestructura.persistencia.ordenes_models import ClienteORM, OrdenPedidoORM
from infraestructura.persistencia.usuarios_models import UsuarioORM
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango


class Command(BaseCommand):
    help = (
        "Siembra de forma idempotente zonas, categorías, productos, lotes, existencias, "
        "clientes, una recepción borrador y órdenes pendientes sobre ALM001 sin modificar "
        "usuarios ni ubicaciones existentes."
    )

    def handle(self, *args, **options) -> None:
        almacen = AlmacenORM.objects.filter(codigo="ALM001", eliminado=False).first()
        if almacen is None:
            raise CommandError("No existe el almacén base ALM001 requerido para la demostración.")

        admin_orm = (
            UsuarioORM.objects.filter(rol__codigo="ADMINISTRADOR", is_active=True)
            .order_by("creado_en")
            .first()
        )
        if admin_orm is None:
            raise CommandError(
                "No existe un usuario ADMINISTRADOR activo. Ejecuta 'crear_administrador' primero."
            )
        actor = RepositorioUsuariosDjango().obtener_por_id(admin_orm.id)
        if actor is None:
            raise CommandError("No se pudo cargar la entidad del administrador activo.")

        ubicaciones = {
            u.codigo_ubicacion: u
            for u in UbicacionORM.objects.filter(almacen=almacen, eliminado=False).select_related("pasillo")
        }
        requeridas = (
            "ALM001-P01-E01-N01",
            "ALM001-P02-E01-N01",
            "ALM001-P02-E02-N01",
            "ALM001-P03-E01-N01",
            "ALM001-P03-E02-N01",
            "ALM001-P03-E03-N01",
            "ALM001-P04-E01-N01",
            "ALM001-P04-E02-N01",
        )
        faltantes = [cod for cod in requeridas if cod not in ubicaciones]
        if faltantes:
            raise CommandError(f"Faltan ubicaciones base en ALM001: {', '.join(faltantes)}")

        with transaction.atomic():
            zona_norte, _ = ZonaOperativaORM.objects.get_or_create(
                almacen=almacen,
                codigo="Z-NORTE",
                defaults={"nombre": "Zona Norte (Pasillos P01-P02)", "activa": True},
            )
            zona_sur, _ = ZonaOperativaORM.objects.get_or_create(
                almacen=almacen,
                codigo="Z-SUR",
                defaults={"nombre": "Zona Sur (Pasillos P03-P04)", "activa": True},
            )
            UbicacionORM.objects.filter(
                almacen=almacen,
                pasillo__codigo__in=("P01", "P02"),
                zona_operativa__isnull=True,
            ).update(zona_operativa=zona_norte)
            UbicacionORM.objects.filter(
                almacen=almacen,
                pasillo__codigo__in=("P03", "P04"),
                zona_operativa__isnull=True,
            ).update(zona_operativa=zona_sur)

            cat_svc = construir_categoria_service()
            categorias: dict[str, CategoriaORM] = {}
            for codigo, nombre, desc in (
                ("CAT001", "Electrónica", "Periféricos y equipos electrónicos"),
                ("CAT002", "Herramientas", "Herramientas manuales y eléctricas"),
                ("CAT003", "Materiales de embalaje", "Insumos de empaque y despacho"),
            ):
                existente = CategoriaORM.objects.filter(codigo=codigo, eliminado=False).first()
                if existente is None:
                    dto = cat_svc.crear(
                        dto=CrearCategoriaDTO(codigo=codigo, nombre=nombre, descripcion=desc),
                        actor=actor,
                    )
                    existente = CategoriaORM.objects.get(id=dto.id)
                categorias[codigo] = existente

            prod_svc = construir_producto_service()
            productos: dict[str, ProductoORM] = {}
            especificaciones = (
                ("ELE001", "Teclado USB", "CAT001", "UND", Decimal("0.500"), Decimal("15.000"), False, "ALM001-P01-E01-N01"),
                ("ELE002", "Mouse inalámbrico", "CAT001", "UND", Decimal("0.150"), Decimal("20.000"), False, "ALM001-P02-E01-N01"),
                ("HER001", "Taladro eléctrico", "CAT002", "UND", Decimal("1.800"), Decimal("5.000"), False, "ALM001-P02-E02-N01"),
                ("HER002", "Juego de destornilladores", "CAT002", "UND", Decimal("0.900"), Decimal("10.000"), False, "ALM001-P03-E02-N01"),
                ("EMB001", "Cinta de embalaje térmica", "CAT003", "UND", Decimal("0.300"), Decimal("8.000"), True, "ALM001-P03-E03-N01"),
            )
            for sku, nombre, cat_cod, um, peso, stock_min, req_venc, ubi_cod in especificaciones:
                prod = ProductoORM.objects.filter(sku=sku, eliminado=False).first()
                if prod is None:
                    dto = prod_svc.crear(
                        dto=CrearProductoDTO(
                            sku=sku,
                            nombre=nombre,
                            categoria_id=categorias[cat_cod].id,
                            unidad_medida=um,
                            peso_kg=peso,
                            ubicacion_principal_id=ubicaciones[ubi_cod].id,
                            stock_minimo=stock_min,
                            requiere_vencimiento=req_venc,
                        ),
                        actor=actor,
                    )
                    prod = ProductoORM.objects.get(id=dto.id)
                productos[sku] = prod

            hoy = timezone.localdate()
            lote_svc = construir_lote_service()
            lotes: dict[str, LoteORM] = {}
            for cod_lote, sku, f_ing, f_venc in (
                ("LOT-HER2-01", "HER002", hoy - timedelta(days=20), None),
                ("LOT-HER2-02", "HER002", hoy - timedelta(days=5), None),
                ("LOT-EMB-PROX", "EMB001", hoy - timedelta(days=5), hoy + timedelta(days=12)),
                ("LOT-EMB-VIG", "EMB001", hoy - timedelta(days=2), hoy + timedelta(days=120)),
            ):
                lote = LoteORM.objects.filter(producto=productos[sku], codigo_lote=cod_lote, eliminado=False).first()
                if lote is None:
                    dto = lote_svc.crear(
                        dto=CrearLoteDTO(
                            producto_id=productos[sku].id,
                            codigo_lote=cod_lote,
                            fecha_ingreso=f_ing,
                            fecha_vencimiento=f_venc,
                        ),
                        actor=actor,
                    )
                    lote = LoteORM.objects.get(id=dto.id)
                lotes[cod_lote] = lote

            mov_svc = construir_movimiento_service()
            entradas = (
                ("demo-seed-ele001-z1", "ELE001", "ALM001-P01-E01-N01", None, Decimal("40.000"), "Abastecimiento Zona Norte"),
                ("demo-seed-ele001-z2", "ELE001", "ALM001-P03-E01-N01", None, Decimal("20.000"), "Respaldo Zona Sur"),
                ("demo-seed-ele002-bajo", "ELE002", "ALM001-P02-E01-N01", None, Decimal("6.000"), "Stock inicial bajo mínimo"),
                ("demo-seed-her001-in", "HER001", "ALM001-P02-E02-N01", None, Decimal("4.000"), "Ingreso taladros demo"),
                ("demo-seed-her002-l1", "HER002", "ALM001-P03-E02-N01", "LOT-HER2-01", Decimal("15.000"), "Lote antiguo destornilladores"),
                ("demo-seed-her002-l2", "HER002", "ALM001-P04-E01-N01", "LOT-HER2-02", Decimal("18.000"), "Lote reciente destornilladores"),
                ("demo-seed-emb001-prox", "EMB001", "ALM001-P04-E02-N01", "LOT-EMB-PROX", Decimal("12.000"), "Lote próximo a vencer"),
                ("demo-seed-emb001-vig", "EMB001", "ALM001-P03-E03-N01", "LOT-EMB-VIG", Decimal("25.000"), "Lote vigente embalaje"),
            )
            for clave, sku, ubi_cod, cod_lote, cant, motivo in entradas:
                if not MovimientoInventarioORM.objects.filter(clave_idempotencia=clave).exists():
                    mov_svc.registrar_entrada(
                        dto=OperacionEntradaDTO(
                            producto_id=productos[sku].id,
                            ubicacion_destino_id=ubicaciones[ubi_cod].id,
                            lote_id=lotes[cod_lote].id if cod_lote else None,
                            cantidad=cant,
                            motivo=motivo,
                            referencia_documental="DEMO-INI-001",
                            clave_idempotencia=clave,
                        ),
                        actor=actor,
                    )

            if not MovimientoInventarioORM.objects.filter(clave_idempotencia="demo-seed-her001-out").exists():
                mov_svc.registrar_salida(
                    dto=OperacionSalidaDTO(
                        producto_id=productos["HER001"].id,
                        ubicacion_origen_id=ubicaciones["ALM001-P02-E02-N01"].id,
                        cantidad=Decimal("4.000"),
                        motivo="Consumo previo para demostrar alerta de agotado",
                        referencia_documental="DEMO-OUT-001",
                        clave_idempotencia="demo-seed-her001-out",
                    ),
                    actor=actor,
                )

            ord_svc = construir_ordenes_service()
            clientes: dict[str, ClienteORM] = {}
            for cod, nombre, correo in (
                ("CLI-001", "Distribuidora Central S.A.", "compras@distcentral.local"),
                ("CLI-002", "Ferretería Industrial Norte", "logistica@ferrenorte.local"),
            ):
                cli = ClienteORM.objects.filter(codigo=cod, eliminado=False).first()
                if cli is None:
                    dto = ord_svc.crear_cliente(
                        dto=CrearClienteDTO(codigo=cod, nombre=nombre, correo=correo),
                        actor=actor,
                    )
                    cli = ClienteORM.objects.get(id=dto.id)
                clientes[cod] = cli

            if not RecepcionMercanciaORM.objects.filter(referencia_documental="GR-DEMO-2026").exists():
                ServicioRecepciones.crear(
                    actor=admin_orm,
                    proveedor="Proveedora Tecnológica Andina",
                    referencia="GR-DEMO-2026",
                    lineas=[
                        {
                            "producto_id": productos["ELE002"].id,
                            "ubicacion_destino_id": ubicaciones["ALM001-P02-E01-N01"].id,
                            "cantidad_esperada": Decimal("20.000"),
                            "cantidad_recibida": Decimal("18.000"),
                        },
                        {
                            "producto_id": productos["HER001"].id,
                            "ubicacion_destino_id": ubicaciones["ALM001-P02-E02-N01"].id,
                            "cantidad_esperada": Decimal("10.000"),
                            "cantidad_recibida": Decimal("10.000"),
                        },
                    ],
                )

            ordenes_demo = (
                (
                    "PED-DEMO-001",
                    "CLI-001",
                    "ALTA",
                    "Pedido multizona demo (ELE001 en Z-NORTE + EMB001 FEFO en Z-SUR)",
                    (
                        ("ELE001", Decimal("2.000")),
                        ("EMB001", Decimal("4.000")),
                    ),
                ),
                (
                    "PED-DEMO-002",
                    "CLI-002",
                    "NORMAL",
                    "Pedido estándar listo para picking individual o batch",
                    (
                        ("ELE001", Decimal("3.000")),
                        ("HER002", Decimal("3.000")),
                    ),
                ),
            )
            for num, cli_cod, prio, obs, lineas in ordenes_demo:
                if not OrdenPedidoORM.objects.filter(numero=num, eliminado=False).exists():
                    ord_svc.crear(
                        dto=CrearOrdenDTO(
                            numero=num,
                            cliente_id=clientes[cli_cod].id,
                            almacen_id=almacen.id,
                            fecha_solicitud=hoy,
                            fecha_requerida=hoy + timedelta(days=2),
                            prioridad=prio,
                            observaciones=obs,
                            lineas=tuple(
                                CrearLineaOrdenDTO(producto_id=productos[sku].id, cantidad=cant)
                                for sku, cant in lineas
                            ),
                        ),
                        actor=actor,
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Datos demo cargados sin alterar cuentas ni topología base de {almacen.codigo}: "
                f"zonas=2, categorias={len(categorias)}, productos={len(productos)}, lotes={len(lotes)}, clientes={len(clientes)}."
            )
        )
