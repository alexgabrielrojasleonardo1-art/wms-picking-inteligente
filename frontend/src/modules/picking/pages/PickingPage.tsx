import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MapPinned, Route, UserRoundPlus } from "lucide-react";

import { useUiStore } from "@/app/store/useUiStore";
import { pickingService } from "@/shared/api/pickingService";
import { ordenesService } from "@/shared/api/ordenesService";
import { usuariosService } from "@/shared/api/usuariosService";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { DataTable, type ColumnaTabla } from "@/shared/components/ui/DataTable";
import { Panel } from "@/shared/components/ui/Panel";
import { ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";
import type { TareaPicking } from "@/shared/types/picking";

function errorTexto(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  return error instanceof Error ? error.message : "No fue posible consultar picking.";
}

const columnas: ColumnaTabla<TareaPicking>[] = [
  { clave: "orden", encabezado: "Orden(es)", render: (tarea) => <span className="font-semibold">{tarea.ordenes?.map((orden) => orden.numero).join(", ") || tarea.numero_orden}</span> },
  { clave: "operario", encabezado: "Operario", render: (tarea) => tarea.operario_nombre },
  { clave: "zona", encabezado: "Zona", render: (tarea) => tarea.zona_codigo || "Sin zona" },
  { clave: "ruta", encabezado: "Ruta", render: (tarea) => <span>{tarea.paradas.length} {tarea.paradas.length === 1 ? "parada" : "paradas"} · {tarea.distancia_planificada_m} m</span> },
  { clave: "algoritmo", encabezado: "Planificación", render: (tarea) => tarea.algoritmo_ruta },
  { clave: "estado", encabezado: "Estado", render: (tarea) => <Badge variante={tarea.estado === "COMPLETADA" ? "operativo" : tarea.estado === "CANCELADA" ? "incidencia" : tarea.estado === "EN_CURSO" ? "acento" : "neutro"}>{tarea.estado.replaceAll("_", " ")}</Badge> },
];

export function PickingPage() {
  const cache = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const [ordenIds, setOrdenIds] = useState<string[]>([]);
  const [operarioId, setOperarioId] = useState("");
  const [porZonas, setPorZonas] = useState(false);
  const [operariosZona, setOperariosZona] = useState<Record<string, string>>({});
  const [reasignacion, setReasignacion] = useState<Record<string, string>>({});
  const tareas = useQuery({ queryKey: ["picking", "tareas"], queryFn: () => pickingService.listar() });
  const consolidacion = useQuery({ queryKey: ["picking", "consolidacion"], queryFn: pickingService.obtenerConsolidacion });
  const ordenes = useQuery({ queryKey: ["picking", "ordenes-planificacion"], queryFn: () => ordenesService.listar() });
  const operarios = useQuery({ queryKey: ["picking", "operarios-disponibles"], queryFn: usuariosService.listarOperariosDisponibles });
  const almacenSeleccionado = (ordenes.data?.resultados ?? []).find((orden) => ordenIds.includes(orden.id))?.almacen_id ?? "";
  const zonas = useQuery({ queryKey: ["almacenes", almacenSeleccionado, "zonas-operativas"], queryFn: () => almacenesService.listarZonas(almacenSeleccionado), enabled: porZonas && Boolean(almacenSeleccionado) });
  const invalidarPicking = async () => {
    await Promise.all([
      cache.invalidateQueries({ queryKey: ["picking"] }),
      cache.invalidateQueries({ queryKey: ["ordenes"] }),
      cache.invalidateQueries({ queryKey: ["despachos"] }),
      cache.invalidateQueries({ queryKey: ["dashboard"] }),
      cache.invalidateQueries({ queryKey: ["indicadores"] }),
      cache.invalidateQueries({ queryKey: ["reportes"] }),
    ]);
  };
  const planificar = useMutation<TareaPicking[] | TareaPicking>({
    mutationFn: () => porZonas
      ? pickingService.planificarLoteZonal({ orden_ids: ordenIds, asignaciones: (zonas.data ?? []).filter((zona) => Boolean(operariosZona[zona.id])).map((zona) => ({ zona_id: zona.id, operario_id: operariosZona[zona.id] })) })
      : ordenIds.length > 1
      ? pickingService.planificarLote({ orden_ids: ordenIds, operario_id: operarioId })
      : pickingService.planificar({ orden_id: ordenIds[0] ?? "", operario_id: operarioId }),
    onSuccess: async (resultado) => {
      setOrdenIds([]);
      setOperarioId("");
      setOperariosZona({});
      setPorZonas(false);
      notificarExito(
        Array.isArray(resultado)
          ? `${resultado.length} tareas zonales asignadas.`
          : `Tarea asignada a ${resultado.operario_nombre}.`,
      );
      await invalidarPicking();
    },
  });
  const cancelar = useMutation({
    mutationFn: pickingService.cancelar,
    onSuccess: async (cancelada) => {
      notificarExito(`Tarea ${cancelada.numero_orden} cancelada y reserva liberada.`);
      await invalidarPicking();
    },
  });
  const reasignar = useMutation({
    mutationFn: ({ tareaId, nuevoOperarioId }: { tareaId: string; nuevoOperarioId: string }) =>
      pickingService.reasignar(tareaId, nuevoOperarioId),
    onSuccess: async (actualizada, variables) => {
      setReasignacion((prev) => ({ ...prev, [variables.tareaId]: "" }));
      notificarExito(`Tarea reasignada a ${actualizada.operario_nombre}.`);
      await invalidarPicking();
    },
  });

  if (tareas.isLoading || ordenes.isLoading || operarios.isLoading || zonas.isLoading) return <LoadingState mensaje="Cargando órdenes, zonas, operarios y tareas…" />;
  const error = tareas.error ?? ordenes.error ?? operarios.error ?? zonas.error ?? consolidacion.error;
  if (error) return <ErrorState mensaje={errorTexto(error)} onReintentar={() => { void tareas.refetch(); void ordenes.refetch(); void operarios.refetch(); void consolidacion.refetch(); }} />;

  const consolidacionPorOrden = new Map((consolidacion.data ?? []).map((c) => [c.orden_id, c]));
  const ordenesDisponibles = (ordenes.data?.resultados ?? []).filter((orden) => {
    if (!["PENDIENTE", "EN_PREPARACION"].includes(orden.estado)) return false;
    const cons = consolidacionPorOrden.get(orden.id);
    if (orden.estado === "EN_PREPARACION" && cons && Number(cons.unidades_faltantes_asignar) <= 0) {
      return false;
    }
    return orden.lineas.some((linea) => Number(linea.cantidad_disponible) > 0);
  });
  const activas = (tareas.data ?? []).filter((tarea) => ["ASIGNADA", "EN_CURSO"].includes(tarea.estado));
  const ocupados = new Set(activas.map((tarea) => tarea.operario_id));
  const operariosDisponibles = (operarios.data ?? []).filter((operario) => !ocupados.has(operario.id));
  const ordenPorId = new Map((ordenes.data?.resultados ?? []).map((orden) => [orden.id, orden]));
  const ahora = new Date();
  const hoy = `${ahora.getFullYear()}-${String(ahora.getMonth() + 1).padStart(2, "0")}-${String(ahora.getDate()).padStart(2, "0")}`;
  const atrasadas = activas.flatMap((tarea) => (tarea.ordenes ?? [{ id: tarea.orden_id, numero: tarea.numero_orden }])
    .filter((orden) => { const fecha = ordenPorId.get(orden.id)?.fecha_requerida; return Boolean(fecha && fecha < hoy); })
    .map((orden) => ({ tarea, numero: orden.numero, fecha: ordenPorId.get(orden.id)?.fecha_requerida ?? "" })));
  const toggleOrden = (id: string) => setOrdenIds((actuales) => {
    const siguientes = actuales.includes(id)
      ? actuales.filter((actual) => actual !== id)
      : [...actuales, id];
    if (siguientes.length === 0) setPorZonas(false);
    return siguientes;
  });

  return (
    <section className="space-y-4">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Operación · asignación</p>
        <h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Picking</h1>
        <p className="mt-1 text-sm text-wms-ink-500">Selecciona una orden o agrupa varias del mismo almacén en una ruta.</p>
      </header>

      <Panel titulo="Planificar y asignar" subtitulo="Las órdenes se reservan dentro de una transacción al crear la tarea.">
        <label className="mb-3 flex items-center gap-2 text-xs text-wms-ink-700"><input type="checkbox" checked={porZonas} disabled={ordenIds.length < 1} onChange={(event) => setPorZonas(event.target.checked)} />Dividir en tareas independientes por zona</label>
        {porZonas ? <div className="mb-3 grid gap-2 sm:grid-cols-2">{(zonas.data ?? []).map((zona) => <label key={zona.id} className="text-xs font-medium text-wms-ink-600">{zona.codigo} · {zona.nombre}<select className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2 text-sm" value={operariosZona[zona.id] ?? ""} onChange={(event) => setOperariosZona((actual) => ({ ...actual, [zona.id]: event.target.value }))}><option value="">Operario de la zona</option>{operariosDisponibles.map((operario) => <option key={operario.id} value={operario.id} disabled={Object.entries(operariosZona).some(([id, asignado]) => id !== zona.id && asignado === operario.id)}>{operario.nombre_completo}</option>)}</select></label>)}{(zonas.data ?? []).length === 0 ? <p className="text-xs text-wms-estado-warn">El almacén no tiene zonas activas configuradas.</p> : null}</div> : null}
        <div className="grid gap-3 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_auto] lg:items-end">
          <fieldset className="max-h-64 space-y-1 overflow-y-auto rounded border border-wms-border p-3">
            <legend className="px-1 text-xs font-medium text-wms-ink-600">Órdenes pendientes compatibles · {ordenIds.length} seleccionadas</legend>
            {ordenesDisponibles.map((orden) => {
              const warehouseSelected = ordenIds.map((id) => ordenPorId.get(id)?.almacen_id).find(Boolean);
              const disabled = Boolean(warehouseSelected && warehouseSelected !== orden.almacen_id && !ordenIds.includes(orden.id));
              const cons = consolidacionPorOrden.get(orden.id);
              return <label key={orden.id} className={`flex items-start gap-2 rounded px-2 py-1.5 text-xs ${disabled ? "opacity-40" : "hover:bg-wms-subtle"}`}>
                <input type="checkbox" className="mt-0.5 accent-wms-amber-500" checked={ordenIds.includes(orden.id)} disabled={disabled} onChange={() => toggleOrden(orden.id)} />
                <span><span className="font-semibold text-wms-ink-900">{orden.numero}</span><span className="ml-1 text-wms-ink-500">{orden.cliente_nombre} · {orden.almacen_codigo} · requerida {orden.fecha_requerida}{orden.estado === "EN_PREPARACION" && cons ? ` · parcial (faltan ${cons.unidades_faltantes_asignar} u.)` : ""}</span></span>
              </label>;
            })}
            {ordenesDisponibles.length === 0 && <p className="text-xs text-wms-ink-500">No hay órdenes pendientes con existencias disponibles.</p>}
          </fieldset>
          {!porZonas ? <label className="text-xs font-medium text-wms-ink-600" htmlFor="picking-operario">Operario disponible
            <select id="picking-operario" className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2 text-sm text-wms-ink-900" value={operarioId} onChange={(e) => setOperarioId(e.target.value)}>
              <option value="">Seleccionar operario</option>
              {operariosDisponibles.map((operario) => <option key={operario.id} value={operario.id}>{operario.nombre_completo} · {operario.username}</option>)}
            </select>
          </label> : <div />}
          <Button variant="primary" disabled={!ordenIds.length || (porZonas ? !Object.values(operariosZona).some(Boolean) : !operarioId)} cargando={planificar.isPending} onClick={() => planificar.mutate()} iconoIzquierda={<UserRoundPlus className="h-4 w-4" />}>
            {porZonas ? `Asignar lote zonal (${ordenIds.length})` : ordenIds.length > 1 ? `Asignar lote (${ordenIds.length})` : "Asignar picking"}
          </Button>
        </div>
        {operariosDisponibles.length === 0 && <p className="mt-2 text-xs text-wms-ink-500">No hay operarios libres para recibir otra tarea.</p>}
        {planificar.error && <p role="alert" className="mt-3 text-sm text-wms-estado-error">{errorTexto(planificar.error)}</p>}
        {planificar.isSuccess && <p role="status" className="mt-3 text-sm text-wms-estado-ok">{Array.isArray(planificar.data) ? `${planificar.data.length} tareas creadas, una por zona.` : `Ruta asignada a ${(planificar.data as TareaPicking).operario_nombre}.`}</p>}
      </Panel>

      <Panel titulo="Carga operativa" subtitulo="Tareas activas por operario y órdenes que superaron su fecha requerida.">
        <div className="flex flex-wrap gap-2">{(operarios.data ?? []).map((operario) => {
          const tarea = activas.find((item) => item.operario_id === operario.id);
          return <div key={operario.id} className="min-w-48 rounded border border-wms-border px-3 py-2 text-xs"><p className="font-semibold text-wms-ink-900">{operario.nombre_completo}</p><p className="text-wms-ink-500">{tarea ? `${tarea.estado.replaceAll("_", " ")} · ${tarea.paradas.length} paradas` : "Disponible"}</p></div>;
        })}</div>
        {atrasadas.length > 0 ? <div className="mt-3 rounded border border-wms-estado-warnBorder bg-wms-estado-warnBg p-3"><p className="text-xs font-semibold text-wms-estado-warn">Órdenes atrasadas</p><ul className="mt-1 text-xs text-wms-ink-700">{atrasadas.map((item) => <li key={`${item.tarea.id}-${item.numero}`}>{item.numero} · venció {item.fecha} · {item.tarea.operario_nombre}</li>)}</ul></div> : <p className="mt-3 text-xs text-wms-ink-500">No hay órdenes activas con fecha requerida vencida.</p>}
      </Panel>

      <Panel titulo="Tareas y rutas" subtitulo="Estado actual de cada ruta de picking compartida o individual.">
        <DataTable datos={tareas.data ?? []} columnas={columnas} obtenerClaveFila={(tarea) => tarea.id} tituloVacio="Sin tareas de picking" descripcionVacia="Las tareas asignadas mostrarán aquí los pedidos incluidos y su ruta." />
        {activas.length ? <div className="mt-3 space-y-2">{activas.map((tarea) => (
          <div key={tarea.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-wms-border px-3 py-2 text-xs">
            <span>{tarea.ordenes?.map((o) => o.numero).join(", ") || tarea.numero_orden} · {tarea.zona_codigo || "Sin zona"} · {tarea.operario_nombre} · {tarea.paradas.reduce((n, parada) => n + parada.lineas.filter((linea) => linea.confirmada).length, 0)}/{tarea.paradas.reduce((n, parada) => n + parada.lineas.length, 0)} líneas confirmadas</span>
            <div className="flex flex-wrap items-center gap-2">
              {tarea.estado === "ASIGNADA" && operariosDisponibles.length > 0 ? (
                <>
                  <select
                    aria-label={`Reasignar tarea ${tarea.id}`}
                    className="h-8 rounded border border-wms-borderStrong bg-white px-2 text-xs text-wms-ink-900"
                    value={reasignacion[tarea.id] ?? ""}
                    onChange={(event) => setReasignacion((prev) => ({ ...prev, [tarea.id]: event.target.value }))}
                  >
                    <option value="">Reasignar operario…</option>
                    {operariosDisponibles.map((op) => <option key={op.id} value={op.id}>{op.nombre_completo}</option>)}
                  </select>
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={!reasignacion[tarea.id]}
                    cargando={reasignar.isPending}
                    onClick={() => reasignar.mutate({ tareaId: tarea.id, nuevoOperarioId: reasignacion[tarea.id] })}
                  >
                    Reasignar
                  </Button>
                </>
              ) : null}
              <Button size="sm" variant="danger" cargando={cancelar.isPending} onClick={() => cancelar.mutate(tarea.id)}>Cancelar y liberar reserva</Button>
            </div>
          </div>
        ))}</div> : null}
        {reasignar.error ? <p role="alert" className="mt-2 text-xs text-wms-estado-error">{errorTexto(reasignar.error)}</p> : null}
      </Panel>
      <Panel titulo="Consolidación de pedidos por zona" subtitulo="Seguimiento por orden de las tareas zonales hasta quedar lista para despacho.">
        {consolidacion.data?.length ? (
          <div className="space-y-2.5">
            {consolidacion.data.map((orden) => (
              <div key={orden.orden_id} className="rounded border border-wms-border p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-semibold text-wms-ink-900">{orden.numero}</span>
                    <span className="ml-2 text-wms-ink-500">{orden.cliente_nombre} · {orden.unidades_atendidas}/{orden.unidades_solicitadas} u. atendidas · {orden.unidades_en_picking} en picking</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variante={orden.listo_para_despacho ? "operativo" : orden.tareas_activas > 0 ? "acento" : "neutro"}>
                      {orden.despacho_numero ? `${orden.despacho_numero} · ${orden.despacho_estado}` : `${orden.tareas_completadas}/${orden.tareas_totales} tareas completadas`}
                    </Badge>
                  </div>
                </div>
                {orden.tareas_zonales.length > 0 ? (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {orden.tareas_zonales.map((tz) => (
                      <span key={tz.tarea_id} className="rounded border border-wms-border bg-wms-subtle px-2 py-1 text-[11px] text-wms-ink-700">
                        {tz.zona_codigo || "General"} · {tz.operario_nombre} · {tz.unidades_confirmadas}/{tz.unidades_asignadas} u. ({tz.estado.replaceAll("_", " ")})
                      </span>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        ) : <p className="text-xs text-wms-ink-500">Sin órdenes en proceso de consolidación.</p>}
      </Panel>
      {(tareas.data ?? []).some((tarea) => tarea.paradas.length > 0) && <Panel titulo="Secuencia de recolección" subtitulo="Cada ubicación aparece una sola vez por tarea; las líneas conservan su orden. ">
        <div className="space-y-3">{tareas.data?.filter((tarea) => tarea.paradas.length > 0).map((tarea) => <div key={tarea.id} className="rounded border border-wms-border p-3">
          <p className="mb-2 text-sm font-semibold">{tarea.ordenes?.map((orden) => orden.numero).join(", ") || tarea.numero_orden} · {tarea.operario_nombre}</p>
          <ol className="flex flex-wrap gap-2">{tarea.paradas.map((parada) => <li key={parada.id} className="inline-flex items-center gap-1 rounded bg-wms-subtle px-2 py-1 text-xs"><MapPinned className="h-3.5 w-3.5 text-wms-amber-600" />{parada.secuencia}. {parada.codigo_ubicacion}</li>)}</ol>
          <p className="mt-2 text-xs text-wms-ink-500">{tarea.paradas.reduce((total, parada) => total + parada.lineas.length, 0)} asignaciones de productos</p>
        </div>)}</div>
      </Panel>}
      <div className="sr-only"><Route aria-hidden="true" /></div>
    </section>
  );
}
