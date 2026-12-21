import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Boxes, Eye, Pencil, Plus, Power, Search } from "lucide-react";
import { Link } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { ProductoFormModal } from "@/modules/inventario/components/InventarioModales";
import { InventarioNav } from "@/modules/inventario/components/InventarioNav";
import {
  BADGE_ESTADO_STOCK,
  formatearCantidad,
} from "@/modules/inventario/utils/formato";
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
import type { Producto } from "@/shared/types/inventario";

export function ProductosPage() {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const permisos = useAuthStore((s) => s.usuario?.rol.permisos ?? []);
  const puedeGestionar = permisos.includes("inventario.gestionar");

  const [busqueda, setBusqueda] = useState("");
  const [filtroCategoria, setFiltroCategoria] = useState("");
  const [filtroEstado, setFiltroEstado] = useState<"activo" | "inactivo" | "">(
    "",
  );
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(15);

  const [modalAbierto, setModalAbierto] = useState(false);
  const [editando, setEditando] = useState<Producto | null>(null);
  const [toggleProducto, setToggleProducto] = useState<Producto | null>(null);

  const consultaCategorias = useQuery({
    queryKey: ["inventario", "categorias", "filtro"],
    queryFn: () =>
      inventarioService.listarCategorias({ pagina: 1, tamano_pagina: 100 }),
  });

  const consulta = useQuery({
    queryKey: [
      "inventario",
      "productos",
      { busqueda, filtroCategoria, filtroEstado, pagina, tamanoPagina },
    ],
    queryFn: () =>
      inventarioService.listarProductos({
        busqueda,
        categoria: filtroCategoria || undefined,
        estado: filtroEstado,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const mutacionEstado = useMutation({
    mutationFn: (prod: Producto) =>
      prod.activo
        ? inventarioService.desactivarProducto(prod.id)
        : inventarioService.activarProducto(prod.id),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      notificarExito(
        actualizado.activo
          ? `Producto ${actualizado.sku} activado.`
          : `Producto ${actualizado.sku} desactivado.`,
      );
      setToggleProducto(null);
    },
  });

  const productos = consulta.data?.resultados ?? [];
  const categorias = consultaCategorias.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Boxes className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Catalogo de Productos
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Administracion de referencias SKU, unidades logisticas, pesos y
              umbrales minimos.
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
            Nuevo producto
          </Button>
        ) : null}
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <InventarioNav />

        <div className="flex flex-col gap-3 border-b border-wms-border px-4 py-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-sm">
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
              placeholder="Buscar por SKU, nombre o codigo de barras..."
              aria-label="Buscar productos"
              className="pl-8"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="w-48">
              <SelectInput
                value={filtroCategoria}
                aria-label="Filtrar por categoria"
                onChange={(e) => {
                  setFiltroCategoria(e.target.value);
                  setPagina(1);
                }}
              >
                <option value="">Todas las categorias</option>
                {categorias.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nombre}
                  </option>
                ))}
              </SelectInput>
            </div>
            <div className="w-36">
              <SelectInput
                value={filtroEstado}
                aria-label="Filtrar por estado"
                onChange={(e) => {
                  setFiltroEstado(e.target.value as "activo" | "inactivo" | "");
                  setPagina(1);
                }}
              >
                <option value="">Todos</option>
                <option value="activo">Activos</option>
                <option value="inactivo">Inactivos</option>
              </SelectInput>
            </div>
          </div>
        </div>

        {consulta.isLoading ? (
          <LoadingState mensaje="Consultando catalogo de productos..." />
        ) : consulta.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje={
                consulta.error instanceof ApiClientError
                  ? consulta.error.message
                  : "No fue posible consultar los productos."
              }
              onReintentar={() => void consulta.refetch()}
            />
          </div>
        ) : productos.length === 0 ? (
          <EmptyState
            titulo="Sin productos registrados"
            descripcion={
              puedeGestionar
                ? "Registra una categoria y tu primer producto SKU para iniciar el control de inventario."
                : "No existen productos que coincidan con los filtros seleccionados."
            }
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      SKU
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Descripcion
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Categoria
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Disponible
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Min.
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Nivel stock
                    </th>
                    <th className="px-4 py-2.5 font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                    <th className="px-4 py-2.5 text-right font-semibold uppercase tracking-wider text-wms-ink-700">
                      Acciones
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {productos.map((prod) => {
                    const estadoStock = BADGE_ESTADO_STOCK[prod.estado_stock];
                    return (
                      <tr
                        key={prod.id}
                        className="transition-colors hover:bg-wms-canvas/70"
                      >
                        <td className="px-4 py-2.5 font-mono font-semibold text-wms-navy-900">
                          <Link
                            to={`/inventario/productos/${prod.id}`}
                            className="hover:underline"
                          >
                            {prod.sku}
                          </Link>
                        </td>
                        <td className="px-4 py-2.5">
                          <p className="font-medium text-wms-ink-900">
                            {prod.nombre}
                          </p>
                          <p className="text-[11px] text-wms-ink-500">
                            {prod.unidad_medida} · {formatearCantidad(prod.peso_kg)} kg
                            {prod.requiere_vencimiento ? " · FEFO" : ""}
                          </p>
                        </td>
                        <td className="px-4 py-2.5 text-wms-ink-700">
                          {prod.categoria_nombre}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono font-semibold text-wms-ink-900 tabular-nums">
                          {formatearCantidad(prod.cantidad_disponible)}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-wms-ink-500 tabular-nums">
                          {formatearCantidad(prod.stock_minimo)}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge variante={estadoStock.variante}>
                            {estadoStock.texto}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variante={prod.activo ? "operativo" : "incidencia"}
                            punto
                          >
                            {prod.activo ? "Activo" : "Inactivo"}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <div className="flex items-center justify-end gap-1.5">
                            <Link
                              to={`/inventario/productos/${prod.id}`}
                              className="inline-flex h-8 items-center gap-1 rounded border border-wms-borderStrong bg-wms-surface px-2.5 text-xs font-medium text-wms-ink-900 hover:bg-wms-subtle"
                            >
                              <Eye className="h-3 w-3" aria-hidden="true" />
                              <span>Ver</span>
                            </Link>
                            {puedeGestionar ? (
                              <>
                                <Button
                                  size="sm"
                                  variant="secondary"
                                  onClick={() => {
                                    setEditando(prod);
                                    setModalAbierto(true);
                                  }}
                                  iconoIzquierda={<Pencil className="h-3 w-3" />}
                                >
                                  Editar
                                </Button>
                                <Button
                                  size="sm"
                                  variant={prod.activo ? "secondary" : "primary"}
                                  onClick={() => setToggleProducto(prod)}
                                  iconoIzquierda={<Power className="h-3 w-3" />}
                                >
                                  {prod.activo ? "Desactivar" : "Activar"}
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

      <ProductoFormModal
        abierto={modalAbierto}
        productoEditando={editando}
        onCerrar={() => {
          setModalAbierto(false);
          setEditando(null);
        }}
      />

      <Modal
        abierto={Boolean(toggleProducto)}
        titulo={
          toggleProducto?.activo
            ? "Confirmar desactivacion de producto"
            : "Confirmar activacion de producto"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionEstado.reset();
          setToggleProducto(null);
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
            {toggleProducto?.activo
              ? `El producto ${toggleProducto.sku} no podra utilizarse en nuevas operaciones de inventario hasta reactivarlo.`
              : `El producto ${toggleProducto?.sku} volvera a estar disponible para operaciones.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionEstado.reset();
                setToggleProducto(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={toggleProducto?.activo ? "danger" : "primary"}
              cargando={mutacionEstado.isPending}
              onClick={() => {
                if (toggleProducto) {
                  mutacionEstado.mutate(toggleProducto);
                }
              }}
            >
              {toggleProducto?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
