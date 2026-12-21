import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Eye,
  Grid3X3,
  Pencil,
  Plus,
  Power,
  Search,
  Warehouse,
} from "lucide-react";
import { Link } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { AlmacenFormModal } from "@/modules/almacenes/components/AlmacenModales";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { ServerPagination } from "@/shared/components/ui/ServerPagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { Almacen } from "@/shared/types/almacenes";

export function AlmacenesPage() {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisosUsuario = useAuthStore(
    (state) => state.usuario?.rol.permisos ?? [],
  );
  const puedeGestionar = permisosUsuario.includes("almacenes.gestionar");

  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState<"activo" | "inactivo" | "">(
    "",
  );
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(10);

  const [modalAbierto, setModalAbierto] = useState(false);
  const [editando, setEditando] = useState<Almacen | null>(null);
  const [toggleAlmacen, setToggleAlmacen] = useState<Almacen | null>(null);

  const consulta = useQuery({
    queryKey: ["almacenes", { busqueda, filtroEstado, pagina, tamanoPagina }],
    queryFn: () =>
      almacenesService.listar({
        busqueda,
        estado: filtroEstado,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const mutacionEstado = useMutation({
    mutationFn: (alm: Almacen) =>
      alm.activo
        ? almacenesService.desactivar(alm.id)
        : almacenesService.activar(alm.id),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      notificarExito(
        actualizado.activo
          ? `Almacen ${actualizado.codigo} activado.`
          : `Almacen ${actualizado.codigo} desactivado.`,
      );
      setToggleAlmacen(null);
    },
  });

  const almacenes = consulta.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Warehouse className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Almacenes y Topologia
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Administracion de sedes logisticas, pasillos y ubicaciones fisicas.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/almacenes/mapa"
            className="inline-flex h-8 items-center gap-1.5 rounded border border-wms-borderStrong bg-wms-surface px-3 text-xs font-medium text-wms-ink-900 transition-colors hover:bg-wms-subtle"
          >
            <Grid3X3 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Mapa de ubicaciones</span>
          </Link>
          {puedeGestionar ? (
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                setEditando(null);
                setModalAbierto(true);
              }}
              iconoIzquierda={<Plus className="h-3.5 w-3.5" />}
            >
              Nuevo almacen
            </Button>
          ) : null}
        </div>
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <div className="flex flex-col gap-3 border-b border-wms-border px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative w-full sm:max-w-sm">
            <Search
              className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-wms-ink-400"
              aria-hidden="true"
            />
            <TextInput
              type="search"
              value={busqueda}
              onChange={(e) => {
                setBusqueda(e.target.value);
                setPagina(1);
              }}
              placeholder="Buscar por nombre, codigo, direccion..."
              aria-label="Buscar almacenes"
              className="pl-8"
            />
          </div>

          <div className="w-40">
            <SelectInput
              value={filtroEstado}
              aria-label="Filtrar por estado"
              onChange={(e) => {
                setFiltroEstado(e.target.value as "activo" | "inactivo" | "");
                setPagina(1);
              }}
            >
              <option value="">Todos los estados</option>
              <option value="activo">Activos</option>
              <option value="inactivo">Inactivos</option>
            </SelectInput>
          </div>
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando almacenes registrados..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje={
                consulta.error instanceof ApiClientError
                  ? consulta.error.message
                  : "No fue posible consultar los almacenes."
              }
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : almacenes.length === 0 ? (
          <EmptyState
            titulo="Sin almacenes registrados"
            descripcion={
              puedeGestionar
                ? "Registra tu primer almacen para comenzar a definir pasillos y ubicaciones fisicas."
                : "No existen almacenes que coincidan con los criterios actuales."
            }
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Nombre
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Codigo
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Direccion
                    </th>
                    <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Pasillos
                    </th>
                    <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Ubicaciones
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Creacion
                    </th>
                    <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Acciones
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {almacenes.map((alm) => (
                    <tr
                      key={alm.id}
                      className="transition-colors hover:bg-wms-canvas/70"
                    >
                      <td className="px-4 py-2.5 font-medium text-wms-ink-900">
                        <Link
                          to={`/almacenes/${alm.id}`}
                          className="hover:text-wms-navy-700 hover:underline"
                        >
                          {alm.nombre}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs font-medium text-wms-navy-900">
                        {alm.codigo}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-wms-ink-700">
                        {alm.direccion || "No registrada"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-wms-ink-900 tabular-nums">
                        {alm.total_pasillos} / {alm.num_pasillos}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-wms-ink-900 tabular-nums">
                        {alm.total_ubicaciones}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variante={alm.activo ? "operativo" : "incidencia"}
                          punto
                        >
                          {alm.activo ? "Activo" : "Inactivo"}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-wms-ink-500 tabular-nums">
                        {new Date(alm.creado_en).toLocaleDateString("es-CO")}
                      </td>
                      <td className="px-4 py-2.5">
                        <div className="flex items-center justify-end gap-1.5">
                          <Link
                            to={`/almacenes/${alm.id}`}
                            className="inline-flex h-8 items-center gap-1 rounded border border-wms-borderStrong bg-wms-surface px-2.5 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
                          >
                            <Eye className="h-3 w-3" aria-hidden="true" />
                            <span>Detalle</span>
                          </Link>
                          {puedeGestionar ? (
                            <>
                              <Button
                                size="sm"
                                variant="secondary"
                                onClick={() => {
                                  setEditando(alm);
                                  setModalAbierto(true);
                                }}
                                iconoIzquierda={<Pencil className="h-3 w-3" />}
                              >
                                Editar
                              </Button>
                              <Button
                                size="sm"
                                variant={alm.activo ? "secondary" : "primary"}
                                onClick={() => setToggleAlmacen(alm)}
                                iconoIzquierda={<Power className="h-3 w-3" />}
                              >
                                {alm.activo ? "Desactivar" : "Activar"}
                              </Button>
                            </>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {consulta.data ? (
              <ServerPagination
                total={consulta.data.total}
                pagina={consulta.data.pagina}
                tamanoPagina={consulta.data.tamano_pagina}
                totalPaginas={consulta.data.total_paginas}
                onCambiarPagina={setPagina}
                onCambiarTamano={(t) => {
                  setTamanoPagina(t);
                  setPagina(1);
                }}
              />
            ) : null}
          </>
        )}
      </div>

      <AlmacenFormModal
        abierto={modalAbierto}
        almacenEditando={editando}
        onCerrar={() => {
          setModalAbierto(false);
          setEditando(null);
        }}
      />

      <Modal
        abierto={Boolean(toggleAlmacen)}
        titulo={
          toggleAlmacen?.activo
            ? "Confirmar desactivacion de almacen"
            : "Confirmar activacion de almacen"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionEstado.reset();
          setToggleAlmacen(null);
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
            {toggleAlmacen?.activo
              ? `El almacen ${toggleAlmacen.codigo} — ${toggleAlmacen.nombre} no podra desactivarse si tiene pasillos, ubicaciones u operaciones activas.`
              : `El almacen ${toggleAlmacen?.codigo} — ${toggleAlmacen?.nombre} volvera a estar habilitado.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionEstado.reset();
                setToggleAlmacen(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={toggleAlmacen?.activo ? "danger" : "primary"}
              cargando={mutacionEstado.isPending}
              onClick={() => {
                if (toggleAlmacen) {
                  mutacionEstado.mutate(toggleAlmacen);
                }
              }}
            >
              {toggleAlmacen?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
