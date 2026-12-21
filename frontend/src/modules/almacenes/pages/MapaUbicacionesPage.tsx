import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Grid3X3,
  PackageOpen,
  Pencil,
  Plus,
  Power,
  Search,
} from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { UbicacionFormModal } from "@/modules/almacenes/components/AlmacenModales";
import {
  BADGE_ESTADO_LOTE,
  formatearCantidad,
  formatearFechaCorta,
} from "@/modules/inventario/utils/formato";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { inventarioService } from "@/shared/api/inventarioService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import {
  FormField,
  SelectInput,
  TextInput,
} from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { Panel } from "@/shared/components/ui/Panel";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { Ubicacion } from "@/shared/types/almacenes";
import type { EstadoLote, EstadoUbicacionMapa } from "@/shared/types/inventario";

type ClasificacionCelda =
  | "disponible"
  | "stock_bajo"
  | "agotado"
  | "sin_inicializar"
  | "inactiva";

function clasificarUbicacion(
  ubic: Ubicacion,
  estadoInventario?: EstadoUbicacionMapa,
): ClasificacionCelda {
  if (!ubic.activo) {
    return "inactiva";
  }
  if (!estadoInventario) {
    return "sin_inicializar";
  }
  return estadoInventario.estado_inventario;
}

const ESTILO_CELDA: Record<
  ClasificacionCelda,
  { clase: string; etiqueta: string }
> = {
  disponible: {
    clase:
      "border-wms-estado-okBorder bg-wms-estado-okBg text-wms-estado-ok hover:border-wms-estado-ok",
    etiqueta: "Disponible",
  },
  stock_bajo: {
    clase:
      "border-wms-estado-warnBorder bg-wms-estado-warnBg text-wms-estado-warn hover:border-wms-estado-warn",
    etiqueta: "Stock bajo",
  },
  agotado: {
    clase:
      "border-wms-estado-errorBorder bg-wms-estado-errorBg text-wms-estado-error hover:border-wms-estado-error",
    etiqueta: "Agotada",
  },
  sin_inicializar: {
    clase:
      "border-wms-borderStrong bg-wms-subtle text-wms-ink-700 hover:border-wms-navy-700",
    etiqueta: "Sin inventario",
  },
  inactiva: {
    clase:
      "border-wms-border bg-wms-canvas text-wms-ink-400 hover:border-wms-borderStrong",
    etiqueta: "Inactiva",
  },
};

export function MapaUbicacionesPage() {
  const { almacenId: almacenParam } = useParams();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisosUsuario = useAuthStore(
    (state) => state.usuario?.rol.permisos ?? [],
  );
  const puedeGestionar = permisosUsuario.includes("almacenes.gestionar");

  const [almacenIdSeleccionado, setAlmacenIdSeleccionado] = useState(
    almacenParam ?? "",
  );
  const [filtroPasillo, setFiltroPasillo] = useState(
    searchParams.get("pasillo") ?? "",
  );
  const [filtroEstante, setFiltroEstante] = useState("");
  const [filtroNivel, setFiltroNivel] = useState<number | "">("");
  const [codigoBusqueda, setCodigoBusqueda] = useState("");

  const [ubicacionActiva, setUbicacionActiva] = useState<Ubicacion | null>(
    null,
  );
  const [modalCrearAbierto, setModalCrearAbierto] = useState(false);
  const [ubicacionEditando, setUbicacionEditando] = useState<Ubicacion | null>(
    null,
  );
  const [toggleUbicacion, setToggleUbicacion] = useState<Ubicacion | null>(
    null,
  );

  const consultaAlmacenes = useQuery({
    queryKey: ["almacenes", "selector"],
    queryFn: () => almacenesService.listar({ pagina: 1, tamano_pagina: 100 }),
  });

  const almacenes = useMemo(
    () => consultaAlmacenes.data?.resultados ?? [],
    [consultaAlmacenes.data],
  );

  useEffect(() => {
    if (almacenParam) {
      setAlmacenIdSeleccionado(almacenParam);
    } else if (!almacenIdSeleccionado && almacenes.length > 0) {
      setAlmacenIdSeleccionado(almacenes[0].id);
    }
  }, [almacenParam, almacenIdSeleccionado, almacenes]);

  const almacenActual = almacenes.find((a) => a.id === almacenIdSeleccionado);

  const consultaPasillos = useQuery({
    queryKey: ["pasillos", almacenIdSeleccionado],
    queryFn: () => almacenesService.listarPasillos(almacenIdSeleccionado),
    enabled: Boolean(almacenIdSeleccionado),
  });

  const consultaUbicaciones = useQuery({
    queryKey: [
      "ubicaciones",
      "mapa",
      {
        almacen: almacenIdSeleccionado,
        pasillo: filtroPasillo,
        estante: filtroEstante,
        nivel: filtroNivel,
      },
    ],
    queryFn: () =>
      almacenesService.listarUbicaciones({
        almacen: almacenIdSeleccionado,
        pasillo: filtroPasillo || undefined,
        estante: filtroEstante || undefined,
        nivel: filtroNivel,
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: Boolean(almacenIdSeleccionado),
  });

  const consultaEstadosMapa = useQuery({
    queryKey: ["inventario", "mapa-ubicaciones", almacenIdSeleccionado],
    queryFn: () => inventarioService.obtenerEstadosMapa(almacenIdSeleccionado),
    enabled: Boolean(almacenIdSeleccionado),
  });

  const consultaZonas = useQuery({
    queryKey: ["almacenes", almacenIdSeleccionado, "zonas-operativas"],
    queryFn: () => almacenesService.listarZonas(almacenIdSeleccionado),
    enabled: Boolean(almacenIdSeleccionado),
  });

  const consultaBusqueda = useQuery({
    queryKey: ["ubicaciones", "buscar", almacenIdSeleccionado, codigoBusqueda],
    queryFn: () =>
      almacenesService.buscarUbicaciones(
        codigoBusqueda,
        almacenIdSeleccionado || undefined,
      ),
    enabled: codigoBusqueda.trim().length >= 2,
  });

  const consultaExistenciasUbicacion = useQuery({
    queryKey: ["inventario", "ubicacion", ubicacionActiva?.id, "existencias"],
    queryFn: () =>
      inventarioService.obtenerExistenciasUbicacion(ubicacionActiva!.id),
    enabled: Boolean(ubicacionActiva?.id),
  });

  const mutacionEstado = useMutation({
    mutationFn: (ubic: Ubicacion) =>
      ubic.activo
        ? almacenesService.desactivarUbicacion(ubic.id)
        : almacenesService.activarUbicacion(ubic.id),
    onSuccess: (actualizada) => {
      void queryClient.invalidateQueries({ queryKey: ["ubicaciones"] });
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({
        queryKey: ["almacen", almacenIdSeleccionado],
      });
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      notificarExito(
        actualizada.activo
          ? `Ubicacion ${actualizada.codigo_ubicacion} activada.`
          : `Ubicacion ${actualizada.codigo_ubicacion} desactivada.`,
      );
      setUbicacionActiva(actualizada);
      setToggleUbicacion(null);
    },
  });

  const mutacionZona = useMutation({
    mutationFn: ({ ubicId, zonaId }: { ubicId: string; zonaId: string | null }) =>
      almacenesService.asignarZonaUbicacion(ubicId, zonaId),
    onSuccess: (resp) => {
      void queryClient.invalidateQueries({ queryKey: ["ubicaciones"] });
      void queryClient.invalidateQueries({ queryKey: ["almacenes", almacenIdSeleccionado, "zonas-operativas"] });
      void queryClient.invalidateQueries({ queryKey: ["almacen", almacenIdSeleccionado, "zonas-operativas"] });
      setUbicacionActiva((prev) =>
        prev && prev.id === resp.ubicacion_id
          ? { ...prev, zona_id: resp.zona_id, zona_codigo: resp.zona_codigo }
          : prev,
      );
      notificarExito(
        resp.zona_codigo
          ? `Ubicación asignada a zona ${resp.zona_codigo}.`
          : "Zona removida de la ubicación.",
      );
    },
  });

  const pasillos = consultaPasillos.data ?? [];
  const estadosPorUbicacion = consultaEstadosMapa.data ?? {};
  const ubicacionesMostradas = useMemo(
    () =>
      codigoBusqueda.trim().length >= 2
        ? (consultaBusqueda.data ?? [])
        : (consultaUbicaciones.data?.resultados ?? []),
    [codigoBusqueda, consultaBusqueda.data, consultaUbicaciones.data],
  );

  const gruposPorPasillo = useMemo(() => {
    const mapa = new Map<
      string,
      {
        pasilloId: string;
        pasilloCodigo: string;
        estantes: Map<string, Ubicacion[]>;
        niveles: Set<number>;
      }
    >();

    for (const ubic of ubicacionesMostradas) {
      let grupo = mapa.get(ubic.pasillo_id);
      if (!grupo) {
        grupo = {
          pasilloId: ubic.pasillo_id,
          pasilloCodigo: ubic.pasillo_codigo,
          estantes: new Map(),
          niveles: new Set(),
        };
        mapa.set(ubic.pasillo_id, grupo);
      }
      const listaEst = grupo.estantes.get(ubic.estante) ?? [];
      listaEst.push(ubic);
      grupo.estantes.set(ubic.estante, listaEst);
      grupo.niveles.add(ubic.nivel);
    }

    return Array.from(mapa.values()).sort((a, b) =>
      a.pasilloCodigo.localeCompare(b.pasilloCodigo),
    );
  }, [ubicacionesMostradas]);

  const clasificacionActiva = ubicacionActiva
    ? clasificarUbicacion(
        ubicacionActiva,
        estadosPorUbicacion[ubicacionActiva.id],
      )
    : null;
  const existenciasActiva = consultaExistenciasUbicacion.data ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <Link
            to={
              almacenIdSeleccionado
                ? `/almacenes/${almacenIdSeleccionado}`
                : "/almacenes"
            }
            className="inline-flex items-center gap-1 text-xs font-medium text-wms-ink-500 hover:text-wms-navy-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Volver a almacenes</span>
          </Link>
          <div className="flex items-center gap-2.5">
            <Grid3X3 className="h-5 w-5 text-wms-navy-900" aria-hidden="true" />
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Mapa de ubicaciones y existencias
            </h1>
          </div>
          <p className="text-sm text-wms-ink-500">
            Estado operativo en tiempo real por pasillo, estante y nivel. Haz
            clic en cualquier celda para ver sus productos y lotes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/inventario/existencias"
            className="inline-flex h-8 items-center rounded border border-wms-borderStrong bg-wms-surface px-3 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
          >
            Ver existencias
          </Link>
          {puedeGestionar && almacenActual ? (
            <Button
              variant="primary"
              size="sm"
              disabled={pasillos.length === 0}
              title={
                pasillos.length === 0
                  ? "Registra al menos un pasillo primero"
                  : "Registrar nueva ubicacion"
              }
              onClick={() => {
                setUbicacionEditando(null);
                setModalCrearAbierto(true);
              }}
              iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
            >
              Nueva ubicacion
            </Button>
          ) : null}
        </div>
      </div>

      <Panel>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <FormField id="mapa-almacen" etiqueta="Almacen">
            <SelectInput
              id="mapa-almacen"
              value={almacenIdSeleccionado}
              onChange={(e) => {
                setAlmacenIdSeleccionado(e.target.value);
                setFiltroPasillo("");
                setUbicacionActiva(null);
              }}
            >
              {almacenes.length === 0 ? (
                <option value="">Sin almacenes</option>
              ) : (
                almacenes.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.codigo} — {a.nombre}
                  </option>
                ))
              )}
            </SelectInput>
          </FormField>

          <FormField id="mapa-pasillo" etiqueta="Pasillo">
            <SelectInput
              id="mapa-pasillo"
              value={filtroPasillo}
              onChange={(e) => setFiltroPasillo(e.target.value)}
            >
              <option value="">Todos los pasillos</option>
              {pasillos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.codigo} {p.nombre ? `— ${p.nombre}` : ""}
                </option>
              ))}
            </SelectInput>
          </FormField>

          <FormField id="mapa-estante" etiqueta="Estante">
            <TextInput
              id="mapa-estante"
              placeholder="Ej. E01"
              className="font-mono uppercase"
              value={filtroEstante}
              onChange={(e) => setFiltroEstante(e.target.value.toUpperCase())}
            />
          </FormField>

          <FormField id="mapa-nivel" etiqueta="Nivel">
            <SelectInput
              id="mapa-nivel"
              value={filtroNivel}
              onChange={(e) =>
                setFiltroNivel(e.target.value ? Number(e.target.value) : "")
              }
            >
              <option value="">Todos los niveles</option>
              {Array.from(
                { length: almacenActual?.num_niveles ?? 0 },
                (_, i) => i + 1,
              ).map((niv) => (
                <option key={niv} value={niv}>
                  Nivel N{String(niv).padStart(2, "0")}
                </option>
              ))}
            </SelectInput>
          </FormField>

          <FormField id="mapa-codigo" etiqueta="Buscar por codigo">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-wms-ink-400"
                aria-hidden="true"
              />
              <TextInput
                id="mapa-codigo"
                placeholder="ALM001-P01..."
                className="pl-8 font-mono uppercase"
                value={codigoBusqueda}
                onChange={(e) => setCodigoBusqueda(e.target.value.toUpperCase())}
              />
            </div>
          </FormField>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-wms-border pt-3 text-xs text-wms-ink-700">
          <div className="flex items-center gap-2">
            <span className="h-3.5 w-3.5 rounded-sm border border-wms-estado-okBorder bg-wms-estado-okBg" />
            <span>Con stock disponible</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-3.5 w-3.5 rounded-sm border border-wms-estado-warnBorder bg-wms-estado-warnBg" />
            <span>Stock bajo</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-3.5 w-3.5 rounded-sm border border-wms-estado-errorBorder bg-wms-estado-errorBg" />
            <span>Agotada (saldo 0)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-3.5 w-3.5 rounded-sm border border-wms-borderStrong bg-wms-subtle" />
            <span>Sin inventario inicializado</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-3.5 w-3.5 rounded-sm border border-wms-border bg-wms-canvas" />
            <span>Inactiva / no disponible</span>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          {consultaAlmacenes.isLoading ||
          consultaUbicaciones.isLoading ||
          consultaBusqueda.isLoading ? (
            <Panel>
              <LoadingState mensaje="Construyendo vista fisica de ubicaciones..." />
            </Panel>
          ) : consultaUbicaciones.isError || consultaBusqueda.isError ? (
            <ErrorState
              mensaje="No fue posible consultar las ubicaciones del almacen."
              onReintentar={() => void consultaUbicaciones.refetch()}
            />
          ) : almacenes.length === 0 ? (
            <Panel>
              <EmptyState
                titulo="No existen almacenes registrados"
                descripcion="Crea primero un almacen y sus pasillos para visualizar el mapa."
              />
            </Panel>
          ) : gruposPorPasillo.length === 0 ? (
            <Panel>
              <EmptyState
                titulo="Sin ubicaciones para los filtros seleccionados"
                descripcion="Registra ubicaciones fisicas en este almacen o ajusta los filtros de busqueda."
              />
            </Panel>
          ) : (
            gruposPorPasillo.map((grupo) => {
              const estantesOrdenados = Array.from(grupo.estantes.keys()).sort();
              const nivelesDesc = Array.from(grupo.niveles).sort((a, b) => b - a);
              return (
                <Panel
                  key={grupo.pasilloId}
                  titulo={`Pasillo ${grupo.pasilloCodigo}`}
                  subtitulo={`${estantesOrdenados.length} estante(s) · ${nivelesDesc.length} nivel(es)`}
                >
                  <div className="overflow-x-auto">
                    <table className="w-full border-separate border-spacing-2 text-left text-xs">
                      <thead>
                        <tr>
                          <th className="w-20 px-2 py-1 font-mono text-[11px] font-semibold uppercase text-wms-ink-500">
                            Nivel
                          </th>
                          {estantesOrdenados.map((est) => (
                            <th
                              key={est}
                              className="min-w-[140px] px-2 py-1 text-center font-mono text-[11px] font-semibold uppercase text-wms-ink-700"
                            >
                              {est}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {nivelesDesc.map((niv) => (
                          <tr key={niv}>
                            <td className="rounded border border-wms-border bg-wms-subtle px-2.5 py-2 text-center font-mono font-semibold text-wms-ink-700">
                              N{String(niv).padStart(2, "0")}
                            </td>
                            {estantesOrdenados.map((est) => {
                              const celdas = (
                                grupo.estantes.get(est) ?? []
                              ).filter((u) => u.nivel === niv);
                              if (celdas.length === 0) {
                                return (
                                  <td
                                    key={est}
                                    className="rounded border border-dashed border-wms-border bg-wms-canvas/60 px-2 py-3 text-center font-mono text-[11px] text-wms-ink-400"
                                  >
                                    Sin registrar
                                  </td>
                                );
                              }
                              const ubic = celdas[0];
                              const estadoInv = estadosPorUbicacion[ubic.id];
                              const clasificacion = clasificarUbicacion(
                                ubic,
                                estadoInv,
                              );
                              const meta = ESTILO_CELDA[clasificacion];
                              const seleccionada =
                                ubicacionActiva?.id === ubic.id;

                              return (
                                <td key={est} className="p-0">
                                  <button
                                    type="button"
                                    onClick={() => setUbicacionActiva(ubic)}
                                    className={`w-full rounded border px-2.5 py-2 text-left transition-colors ${meta.clase} ${
                                      seleccionada
                                        ? "ring-2 ring-wms-amber-500"
                                        : ""
                                    }`}
                                  >
                                    <p className="truncate font-mono text-[11px] font-semibold">
                                      {ubic.codigo_ubicacion}
                                    </p>
                                    <p className="mt-0.5 truncate text-[10px] opacity-90">
                                      {estadoInv
                                        ? `${meta.etiqueta} · ${formatearCantidad(estadoInv.cantidad_disponible)} disp.`
                                        : meta.etiqueta}
                                      {ubic.zona_codigo ? ` · ${ubic.zona_codigo}` : ""}
                                    </p>
                                  </button>
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Panel>
              );
            })
          )}
        </div>

        <Panel
          titulo="Detalle de ubicacion"
          subtitulo="Contenido real e informacion fisica"
          className="h-fit lg:col-span-4"
        >
          {ubicacionActiva ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-wms-border pb-3">
                <span className="font-mono text-sm font-semibold text-wms-navy-900">
                  {ubicacionActiva.codigo_ubicacion}
                </span>
                <Badge
                  variante={
                    clasificacionActiva === "disponible"
                      ? "operativo"
                      : clasificacionActiva === "stock_bajo"
                        ? "advertencia"
                        : clasificacionActiva === "agotado"
                          ? "incidencia"
                          : "neutro"
                  }
                  punto
                >
                  {clasificacionActiva
                    ? ESTILO_CELDA[clasificacionActiva].etiqueta
                    : "Sin datos"}
                </Badge>
              </div>

              <dl className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <dt className="font-semibold uppercase text-wms-ink-500">
                    Almacen
                  </dt>
                  <dd className="mt-0.5 font-mono text-wms-ink-900">
                    {ubicacionActiva.almacen_codigo}
                  </dd>
                </div>
                <div>
                  <dt className="font-semibold uppercase text-wms-ink-500">
                    Pasillo
                  </dt>
                  <dd className="mt-0.5 font-mono text-wms-ink-900">
                    {ubicacionActiva.pasillo_codigo}
                  </dd>
                </div>
                <div>
                  <dt className="font-semibold uppercase text-wms-ink-500">
                    Estante
                  </dt>
                  <dd className="mt-0.5 font-mono text-wms-ink-900">
                    {ubicacionActiva.estante}
                  </dd>
                </div>
                <div>
                  <dt className="font-semibold uppercase text-wms-ink-500">
                    Nivel
                  </dt>
                  <dd className="mt-0.5 font-mono text-wms-ink-900">
                    N{String(ubicacionActiva.nivel).padStart(2, "0")}
                  </dd>
                </div>
                <div className="col-span-2">
                  <dt className="font-semibold uppercase text-wms-ink-500">
                    Zona operativa
                  </dt>
                  <dd className="mt-1">
                    {puedeGestionar ? (
                      <select
                        aria-label="Zona operativa de la ubicación"
                        className="h-8 w-full rounded border border-wms-borderStrong bg-white px-2 text-xs text-wms-ink-900"
                        value={ubicacionActiva.zona_id ?? ""}
                        disabled={mutacionZona.isPending}
                        onChange={(event) =>
                          mutacionZona.mutate({
                            ubicId: ubicacionActiva.id,
                            zonaId: event.target.value || null,
                          })
                        }
                      >
                        <option value="">Sin zona asignada</option>
                        {(consultaZonas.data ?? []).map((zona) => (
                          <option key={zona.id} value={zona.id}>
                            {zona.codigo} · {zona.nombre}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="font-mono text-wms-ink-900">
                        {ubicacionActiva.zona_codigo || "Sin zona asignada"}
                      </span>
                    )}
                  </dd>
                </div>
              </dl>

              <div className="border-t border-wms-border pt-3">
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-wms-ink-700">
                  Existencias en la celda
                </h3>
                {consultaExistenciasUbicacion.isLoading ? (
                  <LoadingState mensaje="Consultando stock de la ubicacion..." />
                ) : consultaExistenciasUbicacion.isError ? (
                  <ErrorState mensaje="No se pudo leer el inventario de esta celda." />
                ) : existenciasActiva.length === 0 ? (
                  <div className="rounded border border-dashed border-wms-border bg-wms-canvas p-3 text-xs text-wms-ink-500">
                    <div className="flex items-center gap-2 font-medium text-wms-ink-700">
                      <PackageOpen
                        className="h-4 w-4 text-wms-ink-400"
                        aria-hidden="true"
                      />
                      <span>Sin inventario inicializado</span>
                    </div>
                    <p className="mt-1 leading-5">
                      Esta ubicacion aun no registra entradas ni saldos
                      asociados.
                    </p>
                  </div>
                ) : (
                  <ul className="space-y-2 text-xs">
                    {existenciasActiva.map((item) => (
                      <li
                        key={item.stock_id}
                        className="rounded border border-wms-border bg-wms-canvas p-2.5"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <Link
                              to={`/inventario/productos/${item.producto_id}`}
                              className="block truncate font-medium text-wms-ink-900 hover:text-wms-navy-700 hover:underline"
                            >
                              {item.producto_nombre}
                            </Link>
                            <p className="font-mono text-[11px] text-wms-ink-500">
                              {item.sku}
                              {item.codigo_lote
                                ? ` · Lote ${item.codigo_lote}`
                                : " · Sin lote"}
                            </p>
                          </div>
                          {item.estado_lote &&
                          item.estado_lote in BADGE_ESTADO_LOTE ? (
                            <Badge
                              variante={
                                BADGE_ESTADO_LOTE[
                                  item.estado_lote as EstadoLote
                                ].variante
                              }
                            >
                              {
                                BADGE_ESTADO_LOTE[
                                  item.estado_lote as EstadoLote
                                ].texto
                              }
                            </Badge>
                          ) : null}
                        </div>

                        <div className="mt-2 grid grid-cols-3 gap-2 border-t border-wms-border pt-2 font-mono text-[11px] tabular-nums">
                          <div>
                            <span className="block font-sans text-[10px] text-wms-ink-500">
                              Disp.
                            </span>
                            <span className="font-semibold text-wms-estado-ok">
                              {formatearCantidad(item.cantidad_disponible)}
                            </span>
                          </div>
                          <div>
                            <span className="block font-sans text-[10px] text-wms-ink-500">
                              Res.
                            </span>
                            <span className="text-wms-ink-900">
                              {formatearCantidad(item.cantidad_reservada)}
                            </span>
                          </div>
                          <div>
                            <span className="block font-sans text-[10px] text-wms-ink-500">
                              Bloq.
                            </span>
                            <span className="text-wms-ink-900">
                              {formatearCantidad(item.cantidad_bloqueada)}
                            </span>
                          </div>
                        </div>
                        {item.fecha_vencimiento_lote ? (
                          <p className="mt-1.5 font-mono text-[10px] text-wms-ink-500">
                            Vence:{" "}
                            {formatearFechaCorta(item.fecha_vencimiento_lote)}
                          </p>
                        ) : null}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {puedeGestionar ? (
                <div className="flex flex-wrap gap-2 border-t border-wms-border pt-3">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      setUbicacionEditando(ubicacionActiva);
                      setModalCrearAbierto(true);
                    }}
                    iconoIzquierda={<Pencil className="h-3 w-3" />}
                  >
                    Editar
                  </Button>
                  <Button
                    size="sm"
                    variant={ubicacionActiva.activo ? "danger" : "primary"}
                    onClick={() => setToggleUbicacion(ubicacionActiva)}
                    iconoIzquierda={<Power className="h-3 w-3" />}
                  >
                    {ubicacionActiva.activo ? "Desactivar" : "Activar"}
                  </Button>
                </div>
              ) : null}
            </div>
          ) : (
            <EmptyState
              titulo="Ninguna ubicacion seleccionada"
              descripcion="Haz clic en cualquier celda del mapa para consultar sus existencias, lotes y acciones."
              icono={<Grid3X3 className="h-5 w-5" aria-hidden="true" />}
            />
          )}
        </Panel>
      </div>

      {almacenActual ? (
        <UbicacionFormModal
          abierto={modalCrearAbierto}
          almacen={almacenActual}
          pasillos={pasillos}
          ubicacionEditando={ubicacionEditando}
          onCerrar={() => {
            setModalCrearAbierto(false);
            setUbicacionEditando(null);
          }}
        />
      ) : null}

      <Modal
        abierto={Boolean(toggleUbicacion)}
        titulo={
          toggleUbicacion?.activo
            ? "Confirmar desactivacion de ubicacion"
            : "Confirmar activacion de ubicacion"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionEstado.reset();
          setToggleUbicacion(null);
        }}
      >
        <div className="space-y-4">
          {mutacionEstado.isError ? (
            <ErrorState
              titulo="No se pudo cambiar el estado"
              mensaje={
                mutacionEstado.error instanceof ApiClientError
                  ? mutacionEstado.error.message
                  : "Intenta nuevamente."
              }
            />
          ) : null}
          <p className="text-xs leading-5 text-wms-ink-700">
            {toggleUbicacion?.activo
              ? `La ubicacion ${toggleUbicacion.codigo_ubicacion} quedara marcada como inactiva (se valida que no tenga stock activo).`
              : `La ubicacion ${toggleUbicacion?.codigo_ubicacion} volvera a estar activa.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionEstado.reset();
                setToggleUbicacion(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={toggleUbicacion?.activo ? "danger" : "primary"}
              cargando={mutacionEstado.isPending}
              onClick={() => {
                if (toggleUbicacion) {
                  mutacionEstado.mutate(toggleUbicacion);
                }
              }}
            >
              {toggleUbicacion?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
