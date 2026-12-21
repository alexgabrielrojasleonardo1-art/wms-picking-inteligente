import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, Plus, Trash2 } from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { inventarioService } from "@/shared/api/inventarioService";
import { recepcionesService, type CrearRecepcionPayload } from "@/shared/api/recepcionesService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";

type FormLinea = CrearRecepcionPayload["lineas"][number];

const lineaVacia = (): FormLinea => ({
  producto_id: "",
  ubicacion_destino_id: "",
  lote_id: "",
  codigo_lote_nuevo: "",
  vencimiento_lote_nuevo: null,
  cantidad_esperada: "1.000",
  cantidad_recibida: "1.000",
});

function errorTexto(error: unknown, respaldo: string): string {
  if (error instanceof ApiClientError) return error.message;
  return error instanceof Error ? error.message : respaldo;
}

export function RecepcionesPage() {
  const cliente = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const productos = useQuery({
    queryKey: ["inventario", "recepciones", "productos"],
    queryFn: () => inventarioService.listarProductos({ tamano_pagina: 100, estado: "activo" }),
  });
  const ubicaciones = useQuery({
    queryKey: ["inventario", "recepciones", "ubicaciones"],
    queryFn: () => almacenesService.listarUbicaciones({ pagina: 1, tamano_pagina: 100, estado: "activo" }),
  });
  const lotes = useQuery({
    queryKey: ["inventario", "recepciones", "lotes"],
    queryFn: () => inventarioService.listarLotes({ estado: "DISPONIBLE", tamano_pagina: 100 }),
  });
  const recepciones = useQuery({
    queryKey: ["inventario", "recepciones"],
    queryFn: () => recepcionesService.listar(),
  });

  const [proveedor, setProveedor] = useState("");
  const [referencia, setReferencia] = useState("");
  const [lineas, setLineas] = useState<FormLinea[]>([lineaVacia()]);

  const crear = useMutation({
    mutationFn: recepcionesService.crear,
    onSuccess: async (creada) => {
      setProveedor("");
      setReferencia("");
      setLineas([lineaVacia()]);
      notificarExito(`Recepción ${creada.codigo} registrada en borrador.`);
      await Promise.all([
        cliente.invalidateQueries({ queryKey: ["inventario", "recepciones"] }),
        cliente.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
    },
  });

  const confirmar = useMutation({
    mutationFn: recepcionesService.confirmar,
    onSuccess: async (confirmada) => {
      notificarExito(`Recepción ${confirmada.codigo} confirmada e ingresada a inventario.`);
      await Promise.all([
        cliente.invalidateQueries({ queryKey: ["inventario"] }),
        cliente.invalidateQueries({ queryKey: ["ordenes"] }),
        cliente.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
    },
  });

  if (productos.isLoading || ubicaciones.isLoading || lotes.isLoading || recepciones.isLoading) {
    return <LoadingState mensaje="Cargando recepciones y destinos de almacenamiento…" />;
  }
  if (productos.error || ubicaciones.error || lotes.error || recepciones.error) {
    return (
      <ErrorState
        mensaje="No se pudieron cargar los datos de recepción."
        onReintentar={() => {
          void productos.refetch();
          void ubicaciones.refetch();
          void lotes.refetch();
          void recepciones.refetch();
        }}
      />
    );
  }

  const guardar = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    crear.mutate({
      proveedor,
      referencia_documental: referencia,
      lineas: lineas.map(({ lote_id, vencimiento_lote_nuevo, codigo_lote_nuevo, ...linea }) => ({
        ...linea,
        lote_id: lote_id || null,
        codigo_lote_nuevo: codigo_lote_nuevo?.trim() || "",
        vencimiento_lote_nuevo: vencimiento_lote_nuevo || null,
      })),
    });
  };

  const actualizarLinea = (indice: number, cambio: Partial<FormLinea>) => {
    setLineas((actuales) => actuales.map((linea, i) => (i === indice ? { ...linea, ...cambio } : linea)));
  };

  return (
    <div className="space-y-5">
      <header className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <ClipboardCheck className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">Recepción de mercancías</h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Registra lo esperado y recibido; confirma para actualizar lotes, existencias y movimientos.
            </p>
          </div>
        </div>
      </header>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />
      </div>

      {puedeGestionar ? (
        <Panel titulo="Nueva recepción" subtitulo="La confirmación registra únicamente las cantidades efectivamente recibidas.">
          <form className="space-y-4" onSubmit={guardar}>
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="text-xs font-medium text-wms-ink-600">
                Proveedor
                <input
                  className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900"
                  placeholder="Ej. Distribuidora Industrial"
                  value={proveedor}
                  onChange={(e) => setProveedor(e.target.value)}
                  maxLength={180}
                />
              </label>
              <label className="text-xs font-medium text-wms-ink-600">
                Guía o referencia
                <input
                  className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900"
                  placeholder="Ej. GR-2026-001"
                  value={referencia}
                  onChange={(e) => setReferencia(e.target.value)}
                  maxLength={100}
                />
              </label>
            </div>
            <div className="space-y-3">
              {lineas.map((linea, indice) => {
                const prodSeleccionado = productos.data?.resultados.find((p) => p.id === linea.producto_id);
                const venceObligatorio = Boolean(
                  prodSeleccionado?.requiere_vencimiento && !linea.lote_id && Number(linea.cantidad_recibida || 0) > 0,
                );
                return (
                  <div key={indice} className="grid gap-3 rounded-md border border-wms-border bg-wms-canvas/40 p-3 sm:grid-cols-2 xl:grid-cols-3">
                    <label className="text-xs font-medium text-wms-ink-600">
                      Producto
                      <select
                        required
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2 text-sm text-wms-ink-900"
                        value={linea.producto_id}
                        onChange={(e) => actualizarLinea(indice, { producto_id: e.target.value, lote_id: "" })}
                      >
                        <option value="">Selecciona producto</option>
                        {(productos.data?.resultados ?? []).map((producto) => (
                          <option key={producto.id} value={producto.id}>
                            {producto.sku} · {producto.nombre}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Ubicación destino
                      <select
                        required
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2 text-sm text-wms-ink-900"
                        value={linea.ubicacion_destino_id}
                        onChange={(e) => actualizarLinea(indice, { ubicacion_destino_id: e.target.value })}
                      >
                        <option value="">Selecciona ubicación</option>
                        {(ubicaciones.data?.resultados ?? []).map((ubicacion) => (
                          <option key={ubicacion.id} value={ubicacion.id}>
                            {ubicacion.codigo_ubicacion}
                            {ubicacion.zona_codigo ? ` (${ubicacion.zona_codigo})` : ""}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Cantidad esperada
                      <input
                        required
                        min="0.001"
                        step="0.001"
                        type="number"
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900"
                        value={linea.cantidad_esperada}
                        onChange={(e) => actualizarLinea(indice, { cantidad_esperada: e.target.value })}
                      />
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Cantidad recibida
                      <input
                        required
                        min="0"
                        step="0.001"
                        type="number"
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900"
                        value={linea.cantidad_recibida}
                        onChange={(e) => actualizarLinea(indice, { cantidad_recibida: e.target.value })}
                      />
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Lote existente
                      <select
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2 text-sm text-wms-ink-900"
                        value={linea.lote_id ?? ""}
                        onChange={(e) =>
                          actualizarLinea(indice, {
                            lote_id: e.target.value,
                            codigo_lote_nuevo: "",
                            vencimiento_lote_nuevo: null,
                          })
                        }
                      >
                        <option value="">Crear o no asignar lote</option>
                        {(lotes.data?.resultados ?? [])
                          .filter((lote) => lote.producto_id === linea.producto_id)
                          .map((lote) => (
                            <option key={lote.id} value={lote.id}>
                              {lote.codigo_lote}
                              {lote.fecha_vencimiento ? ` · vence ${lote.fecha_vencimiento}` : ""}
                            </option>
                          ))}
                      </select>
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Código de lote nuevo (opcional)
                      <input
                        disabled={Boolean(linea.lote_id)}
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm uppercase text-wms-ink-900 disabled:bg-wms-subtle"
                        placeholder="Ej. LOT-2026-01"
                        value={linea.codigo_lote_nuevo}
                        onChange={(e) => actualizarLinea(indice, { codigo_lote_nuevo: e.target.value, lote_id: "" })}
                        maxLength={60}
                      />
                    </label>
                    <label className="text-xs font-medium text-wms-ink-600">
                      Vencimiento del lote {venceObligatorio ? "(obligatorio)" : "(opcional)"}
                      <input
                        required={venceObligatorio}
                        disabled={Boolean(linea.lote_id)}
                        type="date"
                        className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900 disabled:bg-wms-subtle"
                        value={linea.vencimiento_lote_nuevo ?? ""}
                        onChange={(e) => actualizarLinea(indice, { vencimiento_lote_nuevo: e.target.value || null })}
                      />
                    </label>
                    {lineas.length > 1 ? (
                      <div className="flex items-end sm:col-span-2 xl:col-span-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="secondary"
                          iconoIzquierda={<Trash2 className="h-3.5 w-3.5" />}
                          onClick={() => setLineas((actuales) => actuales.filter((_, i) => i !== indice))}
                        >
                          Quitar línea
                        </Button>
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="secondary"
                iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
                onClick={() => setLineas((actuales) => [...actuales, lineaVacia()])}
              >
                Añadir producto
              </Button>
              <Button type="submit" variant="primary" cargando={crear.isPending}>
                Guardar recepción
              </Button>
            </div>
            {crear.error ? (
              <p role="alert" className="text-sm text-wms-estado-error">
                {errorTexto(crear.error, "No se pudo guardar la recepción.")}
              </p>
            ) : null}
          </form>
        </Panel>
      ) : (
        <Panel>
          <p className="text-xs text-wms-ink-500">
            Modo consulta: tu perfil permite auditar las recepciones registradas; el registro y confirmación de ingresos corresponde al perfil Administrador.
          </p>
        </Panel>
      )}

      <Panel titulo="Historial de recepciones" subtitulo={`${recepciones.data?.length ?? 0} registros recientes`}>
        {!recepciones.data?.length ? (
          <EmptyState
            titulo="Aún no hay recepciones registradas"
            descripcion="Las recepciones de proveedores y sus diferencias quedarán trazadas aquí."
          />
        ) : (
          <div className="space-y-3">
            {recepciones.data.map((recepcion) => (
              <article key={recepcion.id} className="rounded-md border border-wms-border p-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-sm font-semibold text-wms-ink-900">
                        {recepcion.codigo} · {recepcion.proveedor || "Proveedor no indicado"}
                      </h2>
                      <Badge variante={recepcion.estado === "CONFIRMADA" ? "operativo" : "acento"}>
                        {recepcion.estado}
                      </Badge>
                    </div>
                    <p className="mt-0.5 text-xs text-wms-ink-500">
                      {recepcion.referencia_documental || "Sin referencia"} · {new Date(recepcion.creado_en).toLocaleString()}
                    </p>
                  </div>
                  {puedeGestionar && recepcion.estado === "BORRADOR" ? (
                    <Button
                      size="sm"
                      variant="primary"
                      cargando={confirmar.isPending}
                      onClick={() => confirmar.mutate(recepcion.id)}
                    >
                      Confirmar ingreso
                    </Button>
                  ) : null}
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full min-w-[640px] text-left text-xs">
                    <thead className="border-b border-wms-border bg-wms-subtle text-wms-ink-600">
                      <tr>
                        <th className="px-2 py-2">Producto</th>
                        <th className="px-2 py-2">Ubicación</th>
                        <th className="px-2 py-2">Lote</th>
                        <th className="px-2 py-2 text-right">Esperado</th>
                        <th className="px-2 py-2 text-right">Recibido</th>
                        <th className="px-2 py-2 text-right">Diferencia</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-wms-border">
                      {recepcion.lineas.map((linea) => (
                        <tr key={linea.id} className="text-wms-ink-700">
                          <td className="px-2 py-2">{linea.sku} · {linea.producto}</td>
                          <td className="px-2 py-2 font-mono">{linea.ubicacion}</td>
                          <td className="px-2 py-2 font-mono">{linea.codigo_lote || "—"}</td>
                          <td className="px-2 py-2 text-right font-mono tabular-nums">{linea.cantidad_esperada}</td>
                          <td className="px-2 py-2 text-right font-mono tabular-nums">{linea.cantidad_recibida}</td>
                          <td className="px-2 py-2 text-right font-mono tabular-nums">{linea.diferencia}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </article>
            ))}
          </div>
        )}
        {confirmar.error ? (
          <p role="alert" className="mt-3 text-sm text-wms-estado-error">
            {errorTexto(confirmar.error, "No se pudo confirmar la recepción.")}
          </p>
        ) : null}
      </Panel>
    </div>
  );
}
