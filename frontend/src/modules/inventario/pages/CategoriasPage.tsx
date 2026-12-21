import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Power, Search, Tags } from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { CategoriaFormModal } from "@/modules/inventario/components/InventarioModales";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import { ApiClientError } from "@/shared/api/httpClient";
import { inventarioService } from "@/shared/api/inventarioService";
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
import type { Categoria } from "@/shared/types/inventario";

export function CategoriasPage() {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState<"activo" | "inactivo" | "">(
    "",
  );
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(20);

  const [modalAbierto, setModalAbierto] = useState(false);
  const [editando, setEditando] = useState<Categoria | null>(null);
  const [toggleCategoria, setToggleCategoria] = useState<Categoria | null>(
    null,
  );

  const consulta = useQuery({
    queryKey: [
      "inventario",
      "categorias",
      { busqueda, filtroEstado, pagina, tamanoPagina },
    ],
    queryFn: () =>
      inventarioService.listarCategorias({
        busqueda,
        estado: filtroEstado,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const mutacionEstado = useMutation({
    mutationFn: (cat: Categoria) =>
      cat.activo
        ? inventarioService.desactivarCategoria(cat.id)
        : inventarioService.activarCategoria(cat.id),
    onSuccess: (actualizada) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      notificarExito(
        actualizada.activo
          ? `Categoria ${actualizada.codigo} activada.`
          : `Categoria ${actualizada.codigo} desactivada.`,
      );
      setToggleCategoria(null);
    },
  });

  const categorias = consulta.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Tags className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Categorias de Producto
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Agrupacion operativa para catalogacion, busquedas y reportes de
              inventario.
            </p>
          </div>
        </div>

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
            Nueva categoria
          </Button>
        ) : null}
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />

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
              placeholder="Buscar por codigo o nombre..."
              aria-label="Buscar categorias"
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
              <option value="activo">Activas</option>
              <option value="inactivo">Inactivas</option>
            </SelectInput>
          </div>
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando categorias..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje="No fue posible consultar las categorias."
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : categorias.length === 0 ? (
          <EmptyState
            titulo="Sin categorias registradas"
            descripcion="Crea tu primera categoria para organizar los productos SKU del almacén."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Codigo
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Nombre
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Descripcion
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Productos activos
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                    {puedeGestionar ? (
                      <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                        Acciones
                      </th>
                    ) : null}
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {categorias.map((cat) => (
                    <tr key={cat.id} className="hover:bg-wms-canvas/70">
                      <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                        {cat.codigo}
                      </td>
                      <td className="px-4 py-2.5 font-medium text-wms-ink-900">
                        {cat.nombre}
                      </td>
                      <td className="px-4 py-2.5 text-wms-ink-700">
                        {cat.descripcion || "—"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-wms-ink-900 tabular-nums">
                        {cat.productos_activos}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variante={cat.activo ? "operativo" : "incidencia"}
                          punto
                        >
                          {cat.activo ? "Activa" : "Inactiva"}
                        </Badge>
                      </td>
                      {puedeGestionar ? (
                        <td className="px-4 py-2.5">
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => {
                                setEditando(cat);
                                setModalAbierto(true);
                              }}
                              iconoIzquierda={<Pencil className="h-3 w-3" />}
                            >
                              Editar
                            </Button>
                            <Button
                              size="sm"
                              variant={cat.activo ? "secondary" : "primary"}
                              onClick={() => setToggleCategoria(cat)}
                              iconoIzquierda={<Power className="h-3 w-3" />}
                            >
                              {cat.activo ? "Desactivar" : "Activar"}
                            </Button>
                          </div>
                        </td>
                      ) : null}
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

      <CategoriaFormModal
        abierto={modalAbierto}
        categoriaEditando={editando}
        onCerrar={() => {
          setModalAbierto(false);
          setEditando(null);
        }}
      />

      <Modal
        abierto={Boolean(toggleCategoria)}
        titulo={
          toggleCategoria?.activo
            ? "Confirmar desactivacion de categoria"
            : "Confirmar activacion de categoria"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionEstado.reset();
          setToggleCategoria(null);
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
            {toggleCategoria?.activo
              ? `La categoria ${toggleCategoria.codigo} — ${toggleCategoria.nombre} quedara inactiva para nuevos productos.`
              : `La categoria ${toggleCategoria?.codigo} — ${toggleCategoria?.nombre} volvera a estar disponible.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionEstado.reset();
                setToggleCategoria(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={toggleCategoria?.activo ? "danger" : "primary"}
              cargando={mutacionEstado.isPending}
              onClick={() => {
                if (toggleCategoria) {
                  mutacionEstado.mutate(toggleCategoria);
                }
              }}
            >
              {toggleCategoria?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
