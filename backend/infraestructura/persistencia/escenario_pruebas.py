"""Constructor reproducible del escenario controlado de pruebas QA para el WMS."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from django.contrib.auth import get_user_model
from django.db import transaction

from apps.almacenes.dtos import CrearAlmacenDTO, CrearPasilloDTO, CrearUbicacionDTO
from apps.almacenes.factoria import (
    construir_almacen_service,
    construir_pasillo_service,
    construir_ubicacion_service,
)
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
from dominio.usuarios.entidades import RolUsuario
from dominio.usuarios.permisos import DEFINICIONES_ROLES
from infraestructura.persistencia.almacenes_models import (
    AlmacenORM,
    PasilloORM,
    UbicacionORM,
)
from infraestructura.persistencia.usuarios_repositorios import RepositorioUsuariosDjango
from infraestructura.persistencia.usuarios_models import RolORM

CLAVE_QA_POR_DEFECTO = "QaWmsSeguro#2026!"


@dataclass(frozen=True)
class EscenarioQAWMS:
    admin_id: UUID
    supervisor_id: UUID
    operario1_id: UUID
    operario2_id: UUID
    almacen_id: UUID
    almacen_codigo: str
    ubicaciones: dict[str, UUID]
    categorias: dict[str, UUID]
    productos: dict[str, UUID]
    lotes: dict[str, UUID]


def _asegurar_roles() -> None:
    for definicion in DEFINICIONES_ROLES:
        RolORM.objects.update_or_create(
            codigo=definicion.codigo,
            defaults={
                "nombre": definicion.nombre,
                "descripcion": definicion.descripcion,
                "permisos": list(definicion.permisos),
                "activo": True,
                "eliminado": False,
            },
        )


def _asegurar_usuario_qa(
    *,
    username: str,
    correo: str,
    nombres: str,
    apellidos: str,
    rol: RolUsuario,
    password: str,
) -> UUID:
    User = get_user_model()
    existente = User.todos_los_registros.filter(username=username).first()
    if existente is not None:
        return existente.id
    creado = User.objects.create_user(
        username=username,
        correo=correo,
        nombres=nombres,
        apellidos=apellidos,
        rol=rol,
        password=password,
    )
    return creado.id


def _asegurar_almacen_referencia(actor_dom) -> tuple[UUID, dict[str, UUID]]:
    alm_exist = AlmacenORM.objects.filter(codigo="ALM001").first()
    if alm_exist is None:
        almacen_svc = construir_almacen_service()
        pasillo_svc = construir_pasillo_service()
        ubicacion_svc = construir_ubicacion_service()

        alm_dto = almacen_svc.crear_almacen(
            dto=CrearAlmacenDTO(
                nombre="Almacén Principal",
                codigo="ALM001",
                descripcion="Sede principal de referencia para operaciones WMS",
                direccion="Zona Logistica Central",
                responsable="Coordinacion Operativa",
                num_pasillos=4,
                num_niveles=3,
            ),
            actor=actor_dom,
        )
        almacen_id = UUID(alm_dto.id)
        for idx in range(1, 5):
            cod_p = f"P{idx:02d}"
            pas_dto = pasillo_svc.crear_pasillo(
                dto=CrearPasilloDTO(
                    almacen_id=almacen_id,
                    codigo=cod_p,
                    nombre=f"Pasillo {cod_p}",
                    orden_secuencia=idx,
                ),
                actor=actor_dom,
            )
            pas_id = UUID(pas_dto.id)
            for est_idx in range(1, 6):
                est = f"E{est_idx:02d}"
                for niv in range(1, 4):
                    ubicacion_svc.crear_ubicacion(
                        dto=CrearUbicacionDTO(
                            almacen_id=almacen_id,
                            pasillo_id=pas_id,
                            estante=est,
                            nivel=niv,
                        ),
                        actor=actor_dom,
                    )
        alm_exist = AlmacenORM.objects.get(id=almacen_id)

    # Validar distribucion exacta de referencia sin duplicar ni alterar ALM001
    pasillos_count = PasilloORM.objects.filter(almacen_id=alm_exist.id).count()
    ubicaciones_qs = UbicacionORM.objects.filter(almacen_id=alm_exist.id)
    estantes_count = ubicaciones_qs.values("estante").distinct().count()
    niveles_count = ubicaciones_qs.values("nivel").distinct().count()
    ubic_map = {u.codigo_ubicacion: u.id for u in ubicaciones_qs}

    if (
        pasillos_count != 4
        or estantes_count != 5
        or niveles_count != 3
        or len(ubic_map) != 60
    ):
        raise ValueError(
            f"Topologia inconsistente en ALM001: pasillos={pasillos_count}, "
            f"estantes={estantes_count}, niveles={niveles_count}, ubicaciones={len(ubic_map)}"
        )

    return alm_exist.id, ubic_map


@transaction.atomic
def construir_escenario_qa(password: str = CLAVE_QA_POR_DEFECTO) -> EscenarioQAWMS:
    """Crea escenario QA aislado y reproducible respetando ALM001 y Service Layer."""
    _asegurar_roles()

    admin_id = _asegurar_usuario_qa(
        username="qa_admin",
        correo="qa.admin@almacen.local",
        nombres="Admin",
        apellidos="Pruebas QA",
        rol=RolUsuario.ADMINISTRADOR,
        password=password,
    )
    supervisor_id = _asegurar_usuario_qa(
        username="qa_supervisor",
        correo="qa.supervisor@almacen.local",
        nombres="Supervisor",
        apellidos="Pruebas QA",
        rol=RolUsuario.SUPERVISOR,
        password=password,
    )
    operario1_id = _asegurar_usuario_qa(
        username="qa_operario1",
        correo="qa.operario1@almacen.local",
        nombres="Operario Uno",
        apellidos="Pruebas QA",
        rol=RolUsuario.OPERARIO,
        password=password,
    )
    operario2_id = _asegurar_usuario_qa(
        username="qa_operario2",
        correo="qa.operario2@almacen.local",
        nombres="Operario Dos",
        apellidos="Pruebas QA",
        rol=RolUsuario.OPERARIO,
        password=password,
    )

    actor_admin = RepositorioUsuariosDjango().obtener_por_id(admin_id)
    assert actor_admin is not None

    almacen_id, ubicaciones = _asegurar_almacen_referencia(actor_admin)

    cat_svc = construir_categoria_service()
    prod_svc = construir_producto_service()
    lote_svc = construir_lote_service()
    mov_svc = construir_movimiento_service()

    categorias: dict[str, UUID] = {}
    for codigo, nombre, desc in (
        ("CAT001", "Electrónica", "Periféricos y equipos electrónicos"),
        ("CAT002", "Herramientas", "Herramientas manuales y eléctricas"),
        ("CAT003", "Materiales de embalaje", "Insumos de empaque y despacho"),
    ):
        c_dto = cat_svc.crear(
            dto=CrearCategoriaDTO(codigo=codigo, nombre=nombre, descripcion=desc),
            actor=actor_admin,
        )
        categorias[codigo] = UUID(c_dto.id)

    especificaciones_productos = (
        ("ELE001", "Teclado USB", "CAT001", "UND", Decimal("0.500"), Decimal("15.000"), False, "ALM001-P01-E01-N01"),
        ("ELE002", "Mouse inalámbrico", "CAT001", "UND", Decimal("0.150"), Decimal("20.000"), False, "ALM001-P02-E01-N01"),
        ("HER001", "Taladro eléctrico", "CAT002", "UND", Decimal("1.800"), Decimal("5.000"), False, "ALM001-P02-E02-N01"),
        ("HER002", "Juego de destornilladores", "CAT002", "UND", Decimal("0.900"), Decimal("10.000"), False, "ALM001-P01-E03-N01"),
        ("EMB001", "Caja de cartón", "CAT003", "UND", Decimal("0.300"), Decimal("8.000"), True, "ALM001-P03-E01-N01"),
    )

    productos: dict[str, UUID] = {}
    for sku, nombre, cat_cod, um, peso, stock_min, req_venc, ubi_cod in especificaciones_productos:
        p_dto = prod_svc.crear(
            dto=CrearProductoDTO(
                sku=sku,
                nombre=nombre,
                categoria_id=categorias[cat_cod],
                unidad_medida=um,
                peso_kg=peso,
                stock_minimo=stock_min,
                requiere_vencimiento=req_venc,
                ubicacion_principal_id=ubicaciones[ubi_cod],
            ),
            actor=actor_admin,
        )
        productos[sku] = UUID(p_dto.id)

    hoy = date.today()
    lotes: dict[str, UUID] = {}
    especificaciones_lotes = (
        ("LOT-HER2-01", "HER002", hoy - timedelta(days=20), None),
        ("LOT-HER2-02", "HER002", hoy - timedelta(days=5), None),
        ("LOT-EMB-PROX", "EMB001", hoy - timedelta(days=5), hoy + timedelta(days=12)),
        ("LOT-EMB-VIG", "EMB001", hoy - timedelta(days=2), hoy + timedelta(days=120)),
    )
    for cod_lote, sku, f_ing, f_venc in especificaciones_lotes:
        l_dto = lote_svc.crear(
            dto=CrearLoteDTO(
                producto_id=productos[sku],
                codigo_lote=cod_lote,
                fecha_ingreso=f_ing,
                fecha_vencimiento=f_venc,
            ),
            actor=actor_admin,
        )
        lotes[cod_lote] = UUID(l_dto.id)

    # 1) ELE001 distribuido en 2 ubicaciones (sin vencimiento) -> ambas VERDE disponible
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["ELE001"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E01-N01"],
            cantidad=Decimal("40.000"),
            motivo="Recepcion inicial teclados zona A",
            referencia_documental="QA-ING-001",
            clave_idempotencia="qa-seed-ele001-1",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["ELE001"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E02-N01"],
            cantidad=Decimal("25.000"),
            motivo="Reposicion teclados zona B",
            referencia_documental="QA-ING-002",
            clave_idempotencia="qa-seed-ele001-2",
        ),
        actor=actor_admin,
    )

    # 2) HER002 con varios lotes en distintas ubicaciones (FIFO) + celda multi-lote (6+6=12 >= min 10)
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["HER002"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E03-N01"],
            lote_id=lotes["LOT-HER2-01"],
            cantidad=Decimal("15.000"),
            motivo="Ingreso lote antiguo destornilladores",
            referencia_documental="QA-ING-003",
            clave_idempotencia="qa-seed-her002-1",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["HER002"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E04-N01"],
            lote_id=lotes["LOT-HER2-02"],
            cantidad=Decimal("18.000"),
            motivo="Ingreso lote reciente destornilladores",
            referencia_documental="QA-ING-004",
            clave_idempotencia="qa-seed-her002-2",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["HER002"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E05-N01"],
            lote_id=lotes["LOT-HER2-01"],
            cantidad=Decimal("6.000"),
            motivo="Reserva estante E05 lote 1",
            referencia_documental="QA-ING-005",
            clave_idempotencia="qa-seed-her002-3",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["HER002"],
            ubicacion_destino_id=ubicaciones["ALM001-P01-E05-N01"],
            lote_id=lotes["LOT-HER2-02"],
            cantidad=Decimal("6.000"),
            motivo="Reserva estante E05 lote 2",
            referencia_documental="QA-ING-006",
            clave_idempotencia="qa-seed-her002-4",
        ),
        actor=actor_admin,
    )

    # 3) ELE002 -> ubicacion con STOCK BAJO (12 < minimo 20) -> AMARILLO en mapa + alerta STOCK_BAJO
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["ELE002"],
            ubicacion_destino_id=ubicaciones["ALM001-P02-E01-N01"],
            cantidad=Decimal("12.000"),
            motivo="Ingreso parcial mouse inalambrico",
            referencia_documental="QA-ING-007",
            clave_idempotencia="qa-seed-ele002-1",
        ),
        actor=actor_admin,
    )

    # 4) HER001 -> ubicacion AGOTADA (entrada 6 + salida 6 = 0) -> ROJO en mapa + alerta AGOTADO
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["HER001"],
            ubicacion_destino_id=ubicaciones["ALM001-P02-E02-N01"],
            cantidad=Decimal("6.000"),
            motivo="Recepcion taladros para despacho inmediato",
            referencia_documental="QA-ING-008",
            clave_idempotencia="qa-seed-her001-1",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_salida(
        dto=OperacionSalidaDTO(
            producto_id=productos["HER001"],
            ubicacion_origen_id=ubicaciones["ALM001-P02-E02-N01"],
            cantidad=Decimal("6.000"),
            motivo="Despacho total de taladros",
            referencia_documental="QA-SAL-001",
            clave_idempotencia="qa-seed-her001-2",
        ),
        actor=actor_admin,
    )

    # 5) EMB001 -> lotes con fecha de vencimiento relativa (FEFO) -> VERDE disponible
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["EMB001"],
            ubicacion_destino_id=ubicaciones["ALM001-P03-E01-N01"],
            lote_id=lotes["LOT-EMB-PROX"],
            cantidad=Decimal("12.000"),
            motivo="Ingreso lote proximo a vencer (FEFO prioritario)",
            referencia_documental="QA-ING-009",
            clave_idempotencia="qa-seed-emb001-1",
        ),
        actor=actor_admin,
    )
    mov_svc.registrar_entrada(
        dto=OperacionEntradaDTO(
            producto_id=productos["EMB001"],
            ubicacion_destino_id=ubicaciones["ALM001-P03-E02-N01"],
            lote_id=lotes["LOT-EMB-VIG"],
            cantidad=Decimal("35.000"),
            motivo="Ingreso lote largo vencimiento",
            referencia_documental="QA-ING-010",
            clave_idempotencia="qa-seed-emb001-2",
        ),
        actor=actor_admin,
    )

    return EscenarioQAWMS(
        admin_id=admin_id,
        supervisor_id=supervisor_id,
        operario1_id=operario1_id,
        operario2_id=operario2_id,
        almacen_id=almacen_id,
        almacen_codigo="ALM001",
        ubicaciones=ubicaciones,
        categorias=categorias,
        productos=productos,
        lotes=lotes,
    )
