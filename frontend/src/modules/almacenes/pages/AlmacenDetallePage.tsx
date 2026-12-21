import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Grid3X3,
  Pencil,
  Plus,
  Power,
  Warehouse,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import {
  AlmacenFormModal,
  PasilloFormModal,
  UbicacionFormModal,
} from "@/modules/almacenes/components/AlmacenModales";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Modal } from "@/shared/components/ui/Modal";
import { Panel } from "@/shared/components/ui/Panel";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { Pasillo } from "@/shared/types/almacenes";

export function AlmacenDetallePage() {
  const { almacenId = "" } = useParams();
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisosUsuario = useAuthStore(
    (state) => state.usuario?.rol.permisos ?? [],
  );
  const puedeGestionar = permisosUsuario.includes("almacenes.gestionar");

  const [editandoAlmacen, setEditandoAlmacen] = useState(false);
  const [modalPasilloAbierto, setModalPasilloAbierto] = useState(false);
  const [pasilloEditando, setPasilloEditando] = useState<Pasillo | null>(null);
  const [togglePasillo, setTogglePasillo] = useState<Pasillo | null>(null);
  const [modalUbicacionAbierto, setModalUbicacionAbierto] = useState(false);
  const [codigoZona, setCodigoZona] = useState("");
  const [nombreZona, setNombreZona] = useState("");

  const consultaResumen = useQuery({
    queryKey: ["almacen", almacenId, "resumen"],
    queryFn: () => almacenesService.obtenerResumen(almacenId),
    enabled: Boolean(almacenId),
  });

  const consultaPasillos = useQuery({
    queryKey: ["pasillos", almacenId],
    queryFn: () => almacenesService.listarPasillos(almacenId),
    enabled: Boolean(almacenId),
  });

  const consultaZonas = useQuery({
    queryKey: ["almacen", almacenId, "zonas-operativas"],
    queryFn: () => almacenesService.listarZonas(almacenId),
    enabled: Boolean(almacenId),
  });

  const mutacionCrearZona = useMutation({
    mutationFn: () =>
      almacenesService.crearZona(almacenId, {
        codigo: codigoZona.trim().toUpperCase(),
        nombre: nombreZona.trim(),
      }),
    onSuccess: (nueva) => {
      void queryClient.invalidateQueries({ queryKey: ["almacen", almacenId, "zonas-operativas"] });
      void queryClient.invalidateQueries({ queryKey: ["almacenes", almacenId, "zonas-operativas"] });
      setCodigoZona("");
      setNombreZona("");
      notificarExito(`Zona ${nueva.codigo} creada.`);
    },
  });

  const mutacionPasilloEstado = useMutation({
    mutationFn: (pas: Pasillo) =>
      pas.activo
        ? almacenesService.desactivarPasillo(pas.id)
        : almacenesService.activarPasillo(pas.id),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["pasillos", almacenId] });
      void queryClient.invalidateQueries({ queryKey: ["almacen", almacenId] });
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      notificarExito(
        actualizado.activo
          ? `Pasillo ${actualizado.codigo} activado.`
          : `Pasillo ${actualizado.codigo} desactivado.`,
      );
      setTogglePasillo(null);
    },
  });

  if (consultaResumen.isLoading) {
    return (
      <Panel>
        <LoadingState mensaje="Cargando topologia del almacen..." />
      </Panel>
    );
  }

  if (consultaResumen.isError || !consultaResumen.data) {
    return (
      <ErrorState
        titulo="No fue posible cargar el almacen"
        mensaje={
          consultaResumen.error instanceof ApiClientError
            ? consultaResumen.error.message
            : "Verifica que el almacen exista."
        }
        onReintentar={() => void consultaResumen.refetch()}
      />
    );
  }

  const resumen = consultaResumen.data;
  const almacen = resumen.almacen;
  const pasillos = consultaPasillos.data ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-1">
          <Link
            to="/almacenes"
            className="inline-flex items-center gap-1 text-xs font-medium text-wms-ink-500 hover:text-wms-navy-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Volver al listado de almacenes</span>
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <Warehouse className="h-5 w-5 text-wms-navy-900" aria-hidden="true" />
            <h1 className="text-xl font-semibold text-wms-ink-900">
              {almacen.nombre}
            </h1>
            <span className="rounded border border-wms-border bg-wms-subtle px-2 py-0.5 font-mono text-xs font-medium text-wms-navy-900">
              {almacen.codigo}
            </span>
            <Badge variante={almacen.activo ? "operativo" : "incidencia"} punto>
              {almacen.activo ? "Activo" : "Inactivo"}
            </Badge>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to={`/almacenes/${almacen.id}/mapa`}
            className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-navy-900 bg-wms-navy-900 px-3 text-xs font-medium text-white hover:bg-wms-navy-700"
          >
            <Grid3X3 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Ver mapa de ubicaciones</span>
          </Link>
          {puedeGestionar ? (
            <>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => setEditandoAlmacen(true)}
                iconoIzquierda={<Pencil className="h-3.5 w-3.5" />}
              >
                Editar almacen
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={pasillos.length === 0}
                title={
                  pasillos.length === 0
                    ? "Registra al menos un pasillo primero"
                    : "Registrar ubicacion"
                }
                onClick={() => setModalUbicacionAbierto(true)}
                iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
              >
                Nueva ubicacion
              </Button>
            </>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Panel
          titulo="Informacion general"
          subtitulo="Datos maestros y capacidad estructural"
          className="lg:col-span-7"
        >
          <dl className="grid grid-cols-1 gap-4 text-xs sm:grid-cols-2">
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Direccion
              </dt>
              <dd className="mt-1 text-sm text-wms-ink-900">
                {almacen.direccion || "No registrada"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Responsable
              </dt>
              <dd className="mt-1 text-sm text-wms-ink-900">
                {almacen.responsable || "No asignado"}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Capacidad configurada
              </dt>
              <dd className="mt-1 font-mono text-sm text-wms-ink-900 tabular-nums">
                {almacen.num_pasillos} pasillos · {almacen.num_niveles} niveles
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                Estado de existencias
              </dt>
              <dd className="mt-1">
                <Link
                  to={`/almacenes/${almacen.id}/mapa`}
                  className="text-xs font-medium text-wms-navy-700 hover:underline"
                >
                  Consultar ocupacion real en el mapa
                </Link>
              </dd>
            </div>
            {almacen.descripcion ? (
              <div className="sm:col-span-2">
                <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                  Descripcion
                </dt>
                <dd className="mt-1 text-sm text-wms-ink-700">
                  {almacen.descripcion}
                </dd>
              </div>
            ) : null}
            {almacen.observaciones ? (
              <div className="sm:col-span-2">
                <dt className="font-semibold uppercase tracking-wider text-wms-ink-500">
                  Observaciones
                </dt>
                <dd className="mt-1 text-sm text-wms-ink-700">
                  {almacen.observaciones}
                </dd>
              </div>
            ) : null}
          </dl>
        </Panel>

        <Panel
          titulo="Resumen topologico"
          subtitulo="Estructura registrada del almacen"
          className="lg:col-span-5"
        >
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded border border-wms-border bg-wms-canvas p-3">
              <p className="text-wms-ink-500">Pasillos registrados</p>
              <p className="mt-1 font-mono text-lg font-semibold text-wms-navy-900 tabular-nums">
                {resumen.pasillos_activos} / {resumen.pasillos_total}
              </p>
              <p className="text-[11px] text-wms-ink-500">activos / total</p>
            </div>
            <div className="rounded border border-wms-border bg-wms-canvas p-3">
              <p className="text-wms-ink-500">Ubicaciones registradas</p>
              <p className="mt-1 font-mono text-lg font-semibold text-wms-navy-900 tabular-nums">
                {resumen.ubicaciones_activas} / {resumen.ubicaciones_total}
              </p>
              <p className="text-[11px] text-wms-ink-500">
                {resumen.ubicaciones_inactivas} inactiva(s)
              </p>
            </div>
            <div className="rounded border border-wms-border bg-wms-canvas p-3">
              <p className="text-wms-ink-500">Estantes distintos</p>
              <p className="mt-1 font-mono text-sm font-semibold text-wms-ink-900">
                {resumen.estantes.length > 0
                  ? resumen.estantes.join(", ")
                  : "Sin registros"}
              </p>
            </div>
            <div className="rounded border border-wms-border bg-wms-canvas p-3">
              <p className="text-wms-ink-500">Niveles utilizados</p>
              <p className="mt-1 font-mono text-sm font-semibold text-wms-ink-900">
                {resumen.niveles.length > 0
                  ? resumen.niveles.map((n) => `N${String(n).padStart(2, "0")}`).join(", ")
                  : "Sin registros"}
              </p>
            </div>
          </div>
        </Panel>
      </div>

      <Panel
        titulo="Zonas operativas de picking"
        subtitulo="Sectores lógicos usados para dividir órdenes en picking paralelo por zonas"
      >
        <div className="space-y-4">
          {consultaZonas.isLoading ? (
            <LoadingState mensaje="Consultando zonas operativas..." />
          ) : (consultaZonas.data ?? []).length === 0 ? (
            <p className="text-xs text-wms-ink-500">
              No hay zonas registradas todavía en este almacén. Puedes crear zonas y asignarlas desde el mapa de ubicaciones.
            </p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {(consultaZonas.data ?? []).map((zona) => (
                <div
                  key={zona.id}
                  className="rounded border border-wms-border bg-wms-canvas px-3 py-2 text-xs"
                >
                  <span className="font-mono font-semibold text-wms-navy-900">
                    {zona.codigo}
                  </span>
                  <span className="ml-1.5 text-wms-ink-700">{zona.nombre}</span>
                  <span className="ml-2 text-wms-ink-500">
                    · {zona.ubicaciones} ubicaciones
                  </span>
                </div>
              ))}
            </div>
          )}

          {puedeGestionar ? (
            <form
              className="grid gap-2 border-t border-wms-border pt-3 sm:grid-cols-[160px_minmax(0,1fr)_auto] sm:items-end"
              onSubmit={(event) => {
                event.preventDefault();
                if (codigoZona.trim() && nombreZona.trim()) {
                  mutacionCrearZona.mutate();
                }
              }}
            >
              <label className="text-xs font-medium text-wms-ink-600">
                Código de zona
                <input
                  aria-label="Código de zona"
                  placeholder="Ej. Z-FRIO"
                  maxLength={30}
                  className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 font-mono text-sm uppercase text-wms-ink-900"
                  value={codigoZona}
                  onChange={(event) => setCodigoZona(event.target.value)}
                />
              </label>
              <label className="text-xs font-medium text-wms-ink-600">
                Nombre descriptivo
                <input
                  aria-label="Nombre de zona"
                  placeholder="Ej. Pasillos refrigerados"
                  maxLength={120}
                  className="mt-1 block h-9 w-full rounded border border-wms-borderStrong bg-white px-2.5 text-sm text-wms-ink-900"
                  value={nombreZona}
                  onChange={(event) => setNombreZona(event.target.value)}
                />
              </label>
              <Button
                type="submit"
                size="sm"
                variant="primary"
                disabled={!codigoZona.trim() || !nombreZona.trim()}
                cargando={mutacionCrearZona.isPending}
                iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
              >
                Crear zona
              </Button>
            </form>
          ) : null}
          {mutacionCrearZona.isError ? (
            <p role="alert" className="text-xs text-wms-estado-error">
              {mutacionCrearZona.error instanceof ApiClientError
                ? mutacionCrearZona.error.message
                : "No fue posible crear la zona."}
            </p>
          ) : null}
        </div>
      </Panel>

      <Panel
        titulo="Gestion de pasillos y distribucion"
        subtitulo="Orden numerico secuencial preparado para algoritmos de picking"
        sinRelleno
        acciones={
          puedeGestionar ? (
            <Button
              size="sm"
              variant="primary"
              onClick={() => {
                setPasilloEditando(null);
                setModalPasilloAbierto(true);
              }}
              iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
            >
              Registrar pasillo
            </Button>
          ) : null
        }
      >
        {consultaPasillos.isLoading ? (
          <LoadingState mensaje="Consultando pasillos..." />
        ) : pasillos.length === 0 ? (
          <EmptyState
            titulo="Sin pasillos registrados"
            descripcion="Agrega pasillos ordenados numericamente para estructurar estantes y ubicaciones."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-wms-border bg-wms-subtle">
                  <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Orden
                  </th>
                  <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Codigo
                  </th>
                  <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Nombre / Descripcion
                  </th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Estantes
                  </th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Ubicaciones
                  </th>
                  <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Estado
                  </th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                    Acciones
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-wms-border">
                {pasillos.map((pas) => {
                  const dist = resumen.distribucion_pasillos.find(
                    (d) => d.pasillo_id === pas.id,
                  );
                  return (
                    <tr
                      key={pas.id}
                      className="transition-colors hover:bg-wms-canvas/70"
                    >
                      <td className="px-4 py-2.5 font-mono text-xs text-wms-ink-700 tabular-nums">
                        #{pas.orden_secuencia}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs font-semibold text-wms-navy-900">
                        {pas.codigo}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-wms-ink-700">
                        {pas.nombre || "Sin descripcion"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-wms-ink-900 tabular-nums">
                        {dist?.estantes_distintos ?? 0}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-wms-ink-900 tabular-nums">
                        {dist?.ubicaciones_activas ?? 0} / {pas.total_ubicaciones}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variante={pas.activo ? "operativo" : "incidencia"}
                          punto
                        >
                          {pas.activo ? "Activo" : "Inactivo"}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5">
                        <div className="flex items-center justify-end gap-1.5">
                          <Link
                            to={`/almacenes/${almacen.id}/mapa?pasillo=${pas.id}`}
                            className="inline-flex h-8 items-center gap-1 rounded border border-wms-borderStrong bg-wms-surface px-2.5 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
                          >
                            <Grid3X3 className="h-3 w-3" aria-hidden="true" />
                            <span>Ubicaciones</span>
                          </Link>
                          {puedeGestionar ? (
                            <>
                              <Button
                                size="sm"
                                variant="secondary"
                                onClick={() => {
                                  setPasilloEditando(pas);
                                  setModalPasilloAbierto(true);
                                }}
                                iconoIzquierda={<Pencil className="h-3 w-3" />}
                              >
                                Editar
                              </Button>
                              <Button
                                size="sm"
                                variant={pas.activo ? "secondary" : "primary"}
                                onClick={() => setTogglePasillo(pas)}
                                iconoIzquierda={<Power className="h-3 w-3" />}
                              >
                                {pas.activo ? "Desactivar" : "Activar"}
                              </Button>
                            </>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <AlmacenFormModal
        abierto={editandoAlmacen}
        almacenEditando={almacen}
        onCerrar={() => setEditandoAlmacen(false)}
      />

      <PasilloFormModal
        abierto={modalPasilloAbierto}
        almacenId={almacen.id}
        pasilloEditando={pasilloEditando}
        siguienteOrden={pasillos.length + 1}
        onCerrar={() => {
          setModalPasilloAbierto(false);
          setPasilloEditando(null);
        }}
      />

      <UbicacionFormModal
        abierto={modalUbicacionAbierto}
        almacen={almacen}
        pasillos={pasillos}
        ubicacionEditando={null}
        onCerrar={() => setModalUbicacionAbierto(false)}
      />

      <Modal
        abierto={Boolean(togglePasillo)}
        titulo={
          togglePasillo?.activo
            ? "Confirmar desactivacion de pasillo"
            : "Confirmar activacion de pasillo"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionPasilloEstado.reset();
          setTogglePasillo(null);
        }}
      >
        <div className="space-y-4">
          {mutacionPasilloEstado.isError ? (
            <ErrorState
              titulo="No se pudo cambiar el estado"
              mensaje={
                mutacionPasilloEstado.error instanceof ApiClientError
                  ? mutacionPasilloEstado.error.message
                  : "Intenta nuevamente."
              }
            />
          ) : null}
          <p className="text-xs leading-5 text-wms-ink-700">
            {togglePasillo?.activo
              ? `El pasillo ${togglePasillo.codigo} no podra desactivarse si tiene ubicaciones activas o stock asociado.`
              : `El pasillo ${togglePasillo?.codigo} volvera a estar activo.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionPasilloEstado.reset();
                setTogglePasillo(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={togglePasillo?.activo ? "danger" : "primary"}
              cargando={mutacionPasilloEstado.isPending}
              onClick={() => {
                if (togglePasillo) {
                  mutacionPasilloEstado.mutate(togglePasillo);
                }
              }}
            >
              {togglePasillo?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
