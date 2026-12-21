import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, Gauge, ListChecks, MapPin, Play } from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { pickingService } from "@/shared/api/pickingService";
import { indicadoresService } from "@/shared/api/indicadoresService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";
import type { TareaPicking } from "@/shared/types/picking";

const estadoEtiqueta: Record<TareaPicking["estado"], string> = {
  ASIGNADA: "Asignada",
  EN_CURSO: "En curso",
  COMPLETADA: "Completada",
  CANCELADA: "Cancelada",
};

function mensaje(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  if (error instanceof Error) return error.message;
  return "No se pudo consultar la operación.";
}

export function MiTareaActualPage() {
  const usuario = useAuthStore((state) => state.usuario);
  const notificarExito = useUiStore((state) => state.notificarExito);
  const cache = useQueryClient();
  const [cantidades, setCantidades] = useState<Record<string, string>>({});
  const [observaciones, setObservaciones] = useState<Record<string, string>>({});
  const consulta = useQuery({ queryKey: ["picking", "actual"], queryFn: pickingService.obtenerActual, refetchInterval: 15000 });
  const invalidar = async () => {
    await Promise.all([
      cache.invalidateQueries({ queryKey: ["picking"] }),
      cache.invalidateQueries({ queryKey: ["indicadores"] }),
      cache.invalidateQueries({ queryKey: ["ordenes"] }),
      cache.invalidateQueries({ queryKey: ["despachos"] }),
    ]);
  };
  const iniciar = useMutation({
    mutationFn: pickingService.iniciar,
    onSuccess: async () => {
      notificarExito("Recorrido de picking iniciado.");
      await invalidar();
    },
  });
  const confirmar = useMutation({
    mutationFn: ({ id, cantidad_real, observacion }: { id: string; cantidad_real: string; observacion: string }) =>
      pickingService.confirmar(id, { cantidad_real, observacion }),
    onSuccess: async (actualizada) => {
      notificarExito(
        actualizada.estado === "COMPLETADA"
          ? "Tarea completada correctamente."
          : "Recolección de línea confirmada.",
      );
      await invalidar();
    },
  });

  if (consulta.isLoading) return <LoadingState mensaje="Cargando tu tarea asignada…" />;
  if (consulta.error) return <ErrorState mensaje={mensaje(consulta.error)} onReintentar={() => void consulta.refetch()} />;
  const tarea = consulta.data;

  return (
    <div className="space-y-4">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Ejecución en piso</p>
        <h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Mi tarea actual</h1>
        <p className="mt-1 text-sm text-wms-ink-500">{usuario?.nombre_completo ?? usuario?.username}</p>
      </header>
      {!tarea ? (
        <Panel><EmptyState titulo="No tienes una tarea activa" descripcion="Cuando tu supervisor asigne una tarea, aparecerá aquí con sus ubicaciones y cantidades." icono={<ClipboardCheck className="h-5 w-5" aria-hidden="true" />} /></Panel>
      ) : (
        <>
          <Panel>
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2"><h2 className="text-lg font-semibold text-wms-ink-900">{tarea.ordenes?.map((o) => o.numero).join(", ") || tarea.numero_orden}</h2><Badge variante={tarea.estado === "EN_CURSO" ? "operativo" : "acento"}>{estadoEtiqueta[tarea.estado]}</Badge></div>
                <p className="mt-1 text-sm text-wms-ink-500">{tarea.zona_codigo ? `Zona ${tarea.zona_codigo} · ` : ""}{tarea.paradas.length} paradas · {tarea.distancia_planificada_m} m planificados · recorrido básico {tarea.distancia_basica_m} m</p>
                {Number(tarea.faltan_unidades) > 0 ? <p className="mt-1 text-sm font-medium text-wms-estado-warn">Faltan {tarea.faltan_unidades} unidades por disponibilidad.</p> : null}
              </div>
              {tarea.estado === "ASIGNADA" ? <Button variant="primary" cargando={iniciar.isPending} iconoIzquierda={<Play className="h-4 w-4" />} onClick={() => iniciar.mutate(tarea.id)}>Iniciar recorrido</Button> : null}
            </div>
            {iniciar.error ? <p role="alert" className="mt-3 text-sm text-wms-estado-error">{mensaje(iniciar.error)}</p> : null}
          </Panel>
          {tarea.paradas.map((parada) => (
            <Panel key={parada.id}>
              <header className="mb-3 flex items-center gap-3 border-b border-wms-border pb-3">
                <span className="flex h-8 w-8 items-center justify-center rounded bg-wms-navy-900 text-sm font-semibold text-white">{parada.secuencia}</span>
                <div className="min-w-0"><h2 className="flex items-center gap-1.5 font-semibold text-wms-ink-900"><MapPin className="h-4 w-4 text-wms-amber-600" />{parada.codigo_ubicacion}</h2><p className="text-xs text-wms-ink-500">{parada.distancia_desde_anterior_m} m desde la parada anterior</p></div>
              </header>
              <div className="space-y-3">
                {parada.lineas.map((linea) => (
                  <article key={linea.id} className="grid gap-3 border-b border-wms-border pb-3 last:border-0 last:pb-0 md:grid-cols-[minmax(0,1fr)_auto] md:items-start">
                    <div><p className="font-semibold text-wms-ink-900">{linea.sku} · {linea.producto_nombre}</p><p className="mt-0.5 text-xs text-wms-ink-500">Orden {linea.numero_orden} · solicitado {linea.cantidad_solicitada} · asignado {linea.cantidad_asignada}{linea.lote ? ` · lote ${linea.lote}` : ""}</p>{linea.confirmada ? <p className="mt-1 text-xs text-wms-estado-ok">Confirmado: {linea.cantidad_confirmada}{linea.observacion ? ` · ${linea.observacion}` : ""}</p> : null}</div>
                    {!linea.confirmada && tarea.estado === "EN_CURSO" ? (
                      <form className="grid gap-2 sm:grid-cols-[100px_minmax(180px,1fr)_auto]" onSubmit={(evento) => { evento.preventDefault(); confirmar.mutate({ id: linea.id, cantidad_real: cantidades[linea.id] ?? linea.cantidad_asignada, observacion: observaciones[linea.id] ?? "" }); }}>
                        <label className="text-xs text-wms-ink-500">Cantidad real<input aria-label={`Cantidad real ${linea.sku}`} className="mt-1 h-9 w-full rounded border border-wms-borderStrong px-2 text-sm text-wms-ink-900" type="number" min="0" max={linea.cantidad_asignada} step="0.001" value={cantidades[linea.id] ?? linea.cantidad_asignada} onChange={(evento) => { confirmar.reset(); setCantidades((anterior) => ({ ...anterior, [linea.id]: evento.target.value })); }} /></label>
                        <label className="text-xs text-wms-ink-500">{Number(cantidades[linea.id] ?? linea.cantidad_asignada) !== Number(linea.cantidad_asignada) ? "Observación (obligatoria)" : "Observación si hay diferencia"}<input aria-label={`Observación ${linea.sku}`} className="mt-1 h-9 w-full rounded border border-wms-borderStrong px-2 text-sm text-wms-ink-900" value={observaciones[linea.id] ?? ""} onChange={(evento) => { confirmar.reset(); setObservaciones((anterior) => ({ ...anterior, [linea.id]: evento.target.value })); }} /></label>
                        <Button type="submit" variant="primary" cargando={confirmar.isPending} className="self-end">Confirmar</Button>
                      </form>
                    ) : null}
                  </article>
                ))}
              </div>
            </Panel>
          ))}
          {confirmar.error ? <ErrorState titulo="No se guardó la confirmación" mensaje={mensaje(confirmar.error)} /> : null}
        </>
      )}
    </div>
  );
}

export function MisTareasPage() {
  const consulta = useQuery({ queryKey: ["picking", "mis-tareas"], queryFn: pickingService.listarPropias });
  return (
    <div className="space-y-4">
      <header><h1 className="text-xl font-semibold text-wms-ink-900">Mis tareas</h1><p className="mt-1 text-sm text-wms-ink-500">Historial y estado de tus recorridos asignados.</p></header>
      <Panel>
        {consulta.isLoading ? <LoadingState /> : consulta.error ? <ErrorState mensaje={mensaje(consulta.error)} onReintentar={() => void consulta.refetch()} /> : consulta.data?.length ? (
          <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-wms-border text-xs uppercase text-wms-ink-500"><th className="px-3 py-2">Orden(es)</th><th className="px-3 py-2">Zona</th><th className="px-3 py-2">Paradas</th><th className="px-3 py-2">Recorrido</th><th className="px-3 py-2">Estado</th></tr></thead><tbody className="divide-y divide-wms-border">{consulta.data.map((tarea) => <tr key={tarea.id}><td className="px-3 py-3 font-semibold">{tarea.ordenes?.map((o) => o.numero).join(", ") || tarea.numero_orden}</td><td className="px-3 py-3 text-wms-ink-600">{tarea.zona_codigo || "General"}</td><td className="px-3 py-3">{tarea.paradas.length}</td><td className="px-3 py-3">{tarea.distancia_planificada_m} m</td><td className="px-3 py-3"><Badge variante={tarea.estado === "COMPLETADA" ? "operativo" : tarea.estado === "CANCELADA" ? "incidencia" : "acento"}>{estadoEtiqueta[tarea.estado]}</Badge></td></tr>)}</tbody></table></div>
        ) : <EmptyState titulo="No hay tareas registradas" descripcion="Las tareas asignadas y completadas aparecerán aquí." icono={<ListChecks className="h-5 w-5" aria-hidden="true" />} />}
      </Panel>
    </div>
  );
}

export function MiProductividadPage() {
  const consulta = useQuery({ queryKey: ["indicadores", "propios", 30], queryFn: () => indicadoresService.obtenerProductividad(30) });
  if (consulta.isLoading) return <LoadingState mensaje="Calculando tu productividad…" />;
  if (consulta.error) return <ErrorState mensaje={mensaje(consulta.error)} onReintentar={() => void consulta.refetch()} />;
  const datos = consulta.data;
  if (!datos) return null;
  return (
    <div className="space-y-4">
      <header><h1 className="text-xl font-semibold text-wms-ink-900">Mi productividad</h1><p className="mt-1 text-sm text-wms-ink-500">Actividad registrada entre {datos.fecha_inicio} y {datos.fecha_fin}.</p></header>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Panel><p className="text-xs text-wms-ink-500">Tareas completadas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.tareas_completadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Órdenes completadas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.ordenes_completadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Líneas pickeadas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.lineas_pickeadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Precisión</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.precision_porcentaje.toFixed(1)}%</p></Panel>
      </div>
      <Panel titulo="Actividad diaria">
        {datos.diario.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-wms-border text-xs uppercase text-wms-ink-500"><th className="px-3 py-2">Fecha</th><th className="px-3 py-2 text-right">Órdenes</th><th className="px-3 py-2 text-right">Tareas</th></tr></thead><tbody className="divide-y divide-wms-border">{datos.diario.map((item) => <tr key={item.fecha}><td className="px-3 py-2">{item.fecha}</td><td className="px-3 py-2 text-right">{item.ordenes}</td><td className="px-3 py-2 text-right">{item.tareas}</td></tr>)}</tbody></table></div> : <EmptyState titulo="Sin actividad registrada" descripcion="Las tareas completadas aparecerán aquí." icono={<Gauge className="h-5 w-5" aria-hidden="true" />} />}
      </Panel>
    </div>
  );
}
