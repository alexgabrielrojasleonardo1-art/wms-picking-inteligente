import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { despachosService } from "@/shared/api/despachosService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";

function mensajeError(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  if (error instanceof Error) return error.message;
  return "No se pudo confirmar la salida.";
}

export function DespachosPage() {
  const cliente = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("ordenes.gestionar");

  const consulta = useQuery({ queryKey: ["despachos"], queryFn: despachosService.listar });
  const confirmar = useMutation({
    mutationFn: despachosService.confirmar,
    onSuccess: async () => {
      notificarExito("Salida de pedido confirmada correctamente.");
      await Promise.all([
        cliente.invalidateQueries({ queryKey: ["despachos"] }),
        cliente.invalidateQueries({ queryKey: ["ordenes"] }),
        cliente.invalidateQueries({ queryKey: ["picking"] }),
        cliente.invalidateQueries({ queryKey: ["dashboard"] }),
        cliente.invalidateQueries({ queryKey: ["reportes"] }),
        cliente.invalidateQueries({ queryKey: ["indicadores"] }),
      ]);
    },
  });

  if (consulta.isLoading) return <LoadingState mensaje="Cargando pedidos preparados para despacho…" />;
  if (consulta.error) return <ErrorState mensaje="No se pudieron cargar los despachos." onReintentar={() => void consulta.refetch()} />;

  return (
    <section className="space-y-4">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Salida de pedidos · Trazabilidad</p>
        <h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Despachos</h1>
        <p className="mt-1 text-sm text-wms-ink-500">Picking registra la salida de inventario; aquí se valida y confirma la salida física del pedido.</p>
      </header>
      <Panel titulo="Preparación y salida" subtitulo={`${consulta.data?.length ?? 0} pedidos`}>
        {!consulta.data?.length ? (
          <EmptyState
            titulo="No hay pedidos preparados para despacho"
            descripcion="Cuando se completen al 100% las líneas de una orden en picking individual, batch o zonal, aparecerán listas aquí."
          />
        ) : (
          <div className="space-y-3">
            {consulta.data.map((despacho) => (
              <article key={despacho.id} className="rounded-md border border-wms-border p-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-sm font-semibold text-wms-ink-900">{despacho.numero} · Orden {despacho.orden}</h2>
                      <Badge variante={despacho.estado === "DESPACHADO" ? "operativo" : "acento"}>
                        {despacho.estado}
                      </Badge>
                    </div>
                    <p className="mt-0.5 text-xs text-wms-ink-500">{despacho.cliente} · preparado por {despacho.preparado_por}</p>
                    <p className="mt-1 text-xs text-wms-ink-500">{despacho.movimientos_salida} movimientos de salida · {despacho.unidades_despachadas} unidades</p>
                  </div>
                  {despacho.estado === "PREPARADO" ? (
                    puedeGestionar ? (
                      <Button
                        variant="primary"
                        cargando={confirmar.isPending}
                        disabled={confirmar.isPending || despacho.movimientos_salida === 0}
                        onClick={() => confirmar.mutate(despacho.id)}
                      >
                        Confirmar salida
                      </Button>
                    ) : null
                  ) : (
                    <span className="text-xs text-wms-ink-500">
                      Despachado por {despacho.despachado_por} · {despacho.despachado_en ? new Date(despacho.despachado_en).toLocaleString() : ""}
                    </span>
                  )}
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full min-w-[520px] text-left text-xs">
                    <thead className="border-b border-wms-border bg-wms-subtle text-wms-ink-600">
                      <tr>
                        <th className="px-2 py-2">SKU</th>
                        <th className="px-2 py-2">Producto</th>
                        <th className="px-2 py-2 text-right">Pedido</th>
                        <th className="px-2 py-2 text-right">Preparado</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-wms-border">
                      {despacho.lineas.map((linea) => (
                        <tr key={linea.sku} className="text-wms-ink-700">
                          <td className="px-2 py-2 font-mono">{linea.sku}</td>
                          <td className="px-2 py-2">{linea.producto}</td>
                          <td className="px-2 py-2 text-right font-mono tabular-nums">{linea.solicitada}</td>
                          <td className="px-2 py-2 text-right font-mono tabular-nums">{linea.atendida}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </article>
            ))}
          </div>
        )}
        {confirmar.error ? <p role="alert" className="mt-3 text-sm text-wms-estado-error">{mensajeError(confirmar.error)}</p> : null}
      </Panel>
    </section>
  );
}
