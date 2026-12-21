import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardList, Plus, Search, Trash2 } from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { inventarioService } from "@/shared/api/inventarioService";
import { ordenesService } from "@/shared/api/ordenesService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { DataTable, type ColumnaTabla } from "@/shared/components/ui/DataTable";
import { FormField, SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { Panel } from "@/shared/components/ui/Panel";
import type { OrdenPedido } from "@/shared/types/ordenes";

const etiquetaEstado: Record<OrdenPedido["estado"], string> = {
  PENDIENTE: "Pendiente",
  EN_PREPARACION: "En preparación",
  COMPLETADA: "Completada",
  CANCELADA: "Cancelada",
};

interface LineaFormularioOrden {
  producto_id: string;
  cantidad: string;
}

function fechaLocalHoy(diasDesplazamiento = 0): string {
  const fecha = new Date();
  fecha.setDate(fecha.getDate() + diasDesplazamiento);
  const year = fecha.getFullYear();
  const month = String(fecha.getMonth() + 1).padStart(2, "0");
  const day = String(fecha.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function mensajeError(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  if (error instanceof Error) return error.message;
  return "No se pudo completar la operación.";
}

export function OrdenesPage() {
  const cache = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("ordenes.gestionar");

  const [abierto, setAbierto] = useState(false);
  const [busqueda, setBusqueda] = useState("");
  const [clienteId, setClienteId] = useState("");
  const [nuevoCliente, setNuevoCliente] = useState(false);
  const [codigoCliente, setCodigoCliente] = useState("");
  const [nombreCliente, setNombreCliente] = useState("");
  const [correoCliente, setCorreoCliente] = useState("");
  const [numero, setNumero] = useState("");
  const [almacenId, setAlmacenId] = useState("");
  const [lineasForm, setLineasForm] = useState<LineaFormularioOrden[]>([{ producto_id: "", cantidad: "1.000" }]);
  const [prioridad, setPrioridad] = useState("NORMAL");
  const [fechaRequerida, setFechaRequerida] = useState(() => fechaLocalHoy(1));
  const [errorFormulario, setErrorFormulario] = useState("");

  const consulta = useQuery({
    queryKey: ["ordenes", busqueda],
    queryFn: () => ordenesService.listar({ q: busqueda }),
  });
  const clientes = useQuery({
    queryKey: ["ordenes", "clientes"],
    queryFn: () => ordenesService.listarClientes(),
  });
  const almacenes = useQuery({
    queryKey: ["ordenes", "almacenes"],
    queryFn: () => almacenesService.listar({ pagina: 1, tamano_pagina: 100, estado: "activo" }),
  });
  const productos = useQuery({
    queryKey: ["ordenes", "productos"],
    queryFn: () => inventarioService.listarProductos({ pagina: 1, tamano_pagina: 100, estado: "activo" }),
  });

  const mutacionCliente = useMutation({
    mutationFn: () => ordenesService.crearCliente({
      codigo: codigoCliente,
      nombre: nombreCliente,
      correo: correoCliente,
    }),
    onSuccess: (cliente) => {
      setClienteId(cliente.id);
      setNuevoCliente(false);
      setCodigoCliente("");
      setNombreCliente("");
      setCorreoCliente("");
      notificarExito(`Cliente ${cliente.codigo} registrado.`);
      void cache.invalidateQueries({ queryKey: ["ordenes", "clientes"] });
    },
  });

  const mutacionOrden = useMutation({
    mutationFn: () => {
      const hoy = fechaLocalHoy(0);
      const validas = lineasForm.filter((l) => Boolean(l.producto_id) && Number(l.cantidad) > 0);
      if (!clienteId || !almacenId || !numero.trim() || !fechaRequerida || validas.length === 0) {
        throw new Error("Completa número, cliente, almacén, fecha requerida y al menos un producto.");
      }
      const unicos = new Set(validas.map((l) => l.producto_id));
      if (unicos.size !== validas.length) {
        throw new Error("Cada producto debe aparecer una sola vez en la misma orden.");
      }
      return ordenesService.crear({
        numero: numero.trim(),
        cliente_id: clienteId,
        almacen_id: almacenId,
        fecha_solicitud: hoy,
        fecha_requerida: fechaRequerida,
        prioridad,
        lineas: validas.map((l) => ({ producto_id: l.producto_id, cantidad: l.cantidad })),
      });
    },
    onSuccess: async (creada) => {
      notificarExito(`Orden ${creada.numero} creada con ${creada.lineas.length} línea(s).`);
      await Promise.all([
        cache.invalidateQueries({ queryKey: ["ordenes"] }),
        cache.invalidateQueries({ queryKey: ["picking"] }),
        cache.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
      setNumero("");
      setLineasForm([{ producto_id: "", cantidad: "1.000" }]);
      setAbierto(false);
      setErrorFormulario("");
    },
    onError: (error) => setErrorFormulario(mensajeError(error)),
  });

  const columnas = useMemo<ColumnaTabla<OrdenPedido>[]>(() => [
    {
      clave: "numero",
      encabezado: "Orden",
      render: (orden) => <span className="font-semibold">{orden.numero}</span>,
    },
    {
      clave: "cliente",
      encabezado: "Cliente",
      render: (orden) => <div><p className="font-medium">{orden.cliente_nombre}</p><p className="text-xs text-wms-ink-500">{orden.cliente_codigo}</p></div>,
    },
    {
      clave: "almacen",
      encabezado: "Almacén",
      render: (orden) => orden.almacen_codigo,
    },
    {
      clave: "lineas",
      encabezado: "Líneas / faltantes",
      render: (orden) => {
        const faltantes = orden.lineas.filter((linea) => Number(linea.cantidad_disponible) < Number(linea.cantidad_solicitada)).length;
        return (
          <div>
            <span>{orden.lineas.length} línea(s) · {orden.lineas.map((l) => `${l.sku} (${l.cantidad_atendida}/${l.cantidad_solicitada})`).join(", ")}</span>
            {faltantes > 0 && orden.estado === "PENDIENTE" ? (
              <p className="text-xs text-wms-estado-warn">{faltantes} con stock insuficiente</p>
            ) : null}
          </div>
        );
      },
    },
    {
      clave: "fecha",
      encabezado: "Fecha requerida",
      render: (orden) => <span className="tabular-nums">{orden.fecha_requerida}</span>,
    },
    {
      clave: "prioridad",
      encabezado: "Prioridad",
      render: (orden) => <span className="font-medium">{orden.prioridad}</span>,
    },
    {
      clave: "estado",
      encabezado: "Estado",
      render: (orden) => (
        <Badge variante={orden.estado === "COMPLETADA" ? "operativo" : orden.estado === "CANCELADA" ? "incidencia" : "acento"}>
          {etiquetaEstado[orden.estado]}
        </Badge>
      ),
    },
  ], []);

  const abrirFormulario = () => {
    setErrorFormulario("");
    if (!almacenId && almacenes.data?.resultados?.[0]?.id) {
      setAlmacenId(almacenes.data.resultados[0].id);
    }
    setAbierto(true);
  };

  return (
    <section className="space-y-4">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Servicio al cliente · preparación</p>
          <h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Órdenes de pedido</h1>
          <p className="mt-1 text-sm text-wms-ink-500">Revisa prioridades, fechas requeridas y disponibilidad actual por producto.</p>
        </div>
        {puedeGestionar ? (
          <Button variant="primary" iconoIzquierda={<Plus className="h-4 w-4" />} onClick={abrirFormulario}>
            Nueva orden
          </Button>
        ) : null}
      </header>

      <Panel>
        <div className="mb-3 flex items-center gap-2 border-b border-wms-border pb-3">
          <Search className="h-4 w-4 text-wms-ink-500" />
          <TextInput value={busqueda} onChange={(evento) => setBusqueda(evento.target.value)} placeholder="Buscar por número o cliente" aria-label="Buscar órdenes" className="max-w-sm" />
          <span className="ml-auto text-xs text-wms-ink-500">{consulta.data?.total ?? 0} órdenes</span>
        </div>
        <DataTable
          datos={consulta.data?.resultados ?? []}
          columnas={columnas}
          obtenerClaveFila={(orden) => orden.id}
          cargando={consulta.isLoading}
          error={consulta.error ? mensajeError(consulta.error) : null}
          onReintentar={() => void consulta.refetch()}
          tituloVacio="No hay órdenes para mostrar"
          descripcionVacia="Registra una orden para comenzar a revisar disponibilidad y programar su preparación."
        />
      </Panel>

      <Modal abierto={abierto} titulo="Registrar orden" subtitulo="Admite múltiples líneas de SKU y valida la disponibilidad real en almacén." onCerrar={() => setAbierto(false)}>
        <div className="grid gap-3 sm:grid-cols-2">
          <FormField id="numero-orden" etiqueta="Número de orden" obligatorio>
            <TextInput id="numero-orden" value={numero} onChange={(evento) => setNumero(evento.target.value)} placeholder="PED-000123" />
          </FormField>
          <FormField id="prioridad-orden" etiqueta="Prioridad">
            <SelectInput id="prioridad-orden" value={prioridad} onChange={(evento) => setPrioridad(evento.target.value)}>
              <option value="NORMAL">Normal</option><option value="BAJA">Baja</option><option value="ALTA">Alta</option><option value="URGENTE">Urgente</option>
            </SelectInput>
          </FormField>
          {nuevoCliente ? (
            <div className="space-y-3 sm:col-span-2">
              <div className="grid gap-3 sm:grid-cols-3">
                <FormField id="codigo-cliente" etiqueta="Código cliente" obligatorio><TextInput id="codigo-cliente" value={codigoCliente} onChange={(evento) => setCodigoCliente(evento.target.value)} /></FormField>
                <FormField id="nombre-cliente" etiqueta="Razón social" obligatorio><TextInput id="nombre-cliente" value={nombreCliente} onChange={(evento) => setNombreCliente(evento.target.value)} /></FormField>
                <FormField id="correo-cliente" etiqueta="Correo"><TextInput id="correo-cliente" type="email" value={correoCliente} onChange={(evento) => setCorreoCliente(evento.target.value)} /></FormField>
              </div>
              <div className="flex gap-2">
                <Button variant="primary" cargando={mutacionCliente.isPending} onClick={() => mutacionCliente.mutate()}>Guardar cliente</Button>
                <Button onClick={() => setNuevoCliente(false)}>Cancelar</Button>
              </div>
              {mutacionCliente.error ? <p role="alert" className="text-sm text-wms-estado-error">{mensajeError(mutacionCliente.error)}</p> : null}
            </div>
          ) : (
            <FormField id="cliente-orden" etiqueta="Cliente" obligatorio>
              <div className="flex gap-2">
                <SelectInput id="cliente-orden" value={clienteId} onChange={(evento) => setClienteId(evento.target.value)}>
                  <option value="">Seleccionar cliente</option>{(clientes.data ?? []).map((cliente) => <option key={cliente.id} value={cliente.id}>{cliente.codigo} · {cliente.nombre}</option>)}
                </SelectInput>
                <Button size="sm" onClick={() => setNuevoCliente(true)}>Nuevo</Button>
              </div>
            </FormField>
          )}
          <FormField id="almacen-orden" etiqueta="Almacén" obligatorio>
            <SelectInput id="almacen-orden" value={almacenId} onChange={(evento) => setAlmacenId(evento.target.value)}>
              <option value="">Seleccionar almacén</option>
              {(almacenes.data?.resultados ?? []).map((almacen) => <option key={almacen.id} value={almacen.id}>{almacen.codigo} · {almacen.nombre}</option>)}
            </SelectInput>
          </FormField>
          <FormField id="fecha-requerida" etiqueta="Fecha requerida" obligatorio>
            <TextInput id="fecha-requerida" type="date" value={fechaRequerida} onChange={(evento) => setFechaRequerida(evento.target.value)} />
          </FormField>
          <div className="space-y-2 border-t border-wms-border pt-3 sm:col-span-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wide text-wms-ink-700">Productos solicitados</span>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
                onClick={() => setLineasForm((prev) => [...prev, { producto_id: "", cantidad: "1.000" }])}
              >
                Añadir producto
              </Button>
            </div>
            {lineasForm.map((linea, idx) => (
              <div key={idx} className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_120px_auto] sm:items-end">
                <FormField id={`producto-orden-${idx}`} etiqueta={`Producto ${idx + 1}`} obligatorio>
                  <SelectInput
                    id={`producto-orden-${idx}`}
                    value={linea.producto_id}
                    onChange={(evento) =>
                      setLineasForm((prev) => prev.map((item, i) => (i === idx ? { ...item, producto_id: evento.target.value } : item)))
                    }
                  >
                    <option value="">Seleccionar producto</option>
                    {(productos.data?.resultados ?? []).map((producto) => (
                      <option key={producto.id} value={producto.id}>
                        {producto.sku} · {producto.nombre}
                      </option>
                    ))}
                  </SelectInput>
                </FormField>
                <FormField id={`cantidad-orden-${idx}`} etiqueta="Cantidad" obligatorio>
                  <TextInput
                    id={`cantidad-orden-${idx}`}
                    type="number"
                    min="0.001"
                    step="0.001"
                    value={linea.cantidad}
                    onChange={(evento) =>
                      setLineasForm((prev) => prev.map((item, i) => (i === idx ? { ...item, cantidad: evento.target.value } : item)))
                    }
                  />
                </FormField>
                {lineasForm.length > 1 ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    iconoIzquierda={<Trash2 className="h-3.5 w-3.5" />}
                    onClick={() => setLineasForm((prev) => prev.filter((_, i) => i !== idx))}
                  >
                    Quitar
                  </Button>
                ) : <div />}
              </div>
            ))}
          </div>
        </div>
        {errorFormulario ? <p role="alert" className="mt-3 text-sm text-wms-estado-error">{errorFormulario}</p> : null}
        <div className="mt-5 flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button onClick={() => setAbierto(false)}>Cancelar</Button>
          <Button variant="primary" cargando={mutacionOrden.isPending} onClick={() => mutacionOrden.mutate()} iconoIzquierda={<ClipboardList className="h-4 w-4" />}>Guardar orden</Button>
        </div>
      </Modal>
    </section>
  );
}
