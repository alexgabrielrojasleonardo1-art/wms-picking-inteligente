import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { useUiStore } from "@/app/store/useUiStore";
import { almacenesService } from "@/shared/api/almacenesService";
import { ApiClientError } from "@/shared/api/httpClient";
import { inventarioService } from "@/shared/api/inventarioService";
import { Button } from "@/shared/components/ui/Button";
import {
  FormField,
  SelectInput,
  TextInput,
} from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { ErrorState } from "@/shared/components/ui/StateDisplay";
import type {
  Categoria,
  EstadoLote,
  Lote,
  Producto,
} from "@/shared/types/inventario";

const esquemaCategoria = z.object({
  codigo: z
    .string()
    .trim()
    .min(2, "Ingresa un codigo valido.")
    .max(30, "Maximo 30 caracteres."),
  nombre: z
    .string()
    .trim()
    .min(2, "Ingresa el nombre de la categoria.")
    .max(120, "Maximo 120 caracteres."),
  descripcion: z.string().max(500, "Maximo 500 caracteres.").optional(),
});

type FormCategoria = z.infer<typeof esquemaCategoria>;

export function CategoriaFormModal({
  abierto,
  categoriaEditando,
  onCerrar,
}: {
  abierto: boolean;
  categoriaEditando: Categoria | null;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormCategoria>({
    resolver: zodResolver(esquemaCategoria),
    defaultValues: { codigo: "", nombre: "", descripcion: "" },
  });

  useEffect(() => {
    if (abierto) {
      reset({
        codigo: categoriaEditando?.codigo ?? "",
        nombre: categoriaEditando?.nombre ?? "",
        descripcion: categoriaEditando?.descripcion ?? "",
      });
    }
  }, [abierto, categoriaEditando, reset]);

  const mutacion = useMutation({
    mutationFn: (datos: FormCategoria) =>
      categoriaEditando
        ? inventarioService.actualizarCategoria(categoriaEditando.id, {
            codigo: datos.codigo.toUpperCase(),
            nombre: datos.nombre,
            descripcion: datos.descripcion ?? "",
          })
        : inventarioService.crearCategoria({
            codigo: datos.codigo.toUpperCase(),
            nombre: datos.nombre,
            descripcion: datos.descripcion ?? "",
          }),
    onSuccess: (guardada) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      notificarExito(
        categoriaEditando
          ? `Categoria ${guardada.codigo} actualizada correctamente.`
          : `Categoria ${guardada.codigo} registrada correctamente.`,
      );
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={abierto}
      titulo={categoriaEditando ? "Editar categoria" : "Nueva categoria"}
      subtitulo="Clasificacion operativa para el catalogo de productos."
      anchoMaximo="md"
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        className="space-y-4"
        onSubmit={handleSubmit((valores) => mutacion.mutate(valores))}
      >
        {mutacion.isError ? (
          <ErrorState
            titulo="No se pudo guardar la categoria"
            mensaje={
              mutacion.error instanceof ApiClientError
                ? mutacion.error.message
                : "Verifica los datos ingresados."
            }
          />
        ) : null}

        <FormField
          id="cat-codigo"
          etiqueta="Codigo"
          obligatorio
          error={errors.codigo?.message}
        >
          <TextInput
            id="cat-codigo"
            placeholder="Ej. HER"
            className="font-mono uppercase"
            conError={Boolean(errors.codigo)}
            {...register("codigo")}
          />
        </FormField>

        <FormField
          id="cat-nombre"
          etiqueta="Nombre"
          obligatorio
          error={errors.nombre?.message}
        >
          <TextInput
            id="cat-nombre"
            placeholder="Ej. Herramientas"
            conError={Boolean(errors.nombre)}
            {...register("nombre")}
          />
        </FormField>

        <FormField
          id="cat-descripcion"
          etiqueta="Descripcion"
          error={errors.descripcion?.message}
        >
          <TextInput
            id="cat-descripcion"
            placeholder="Descripcion operativa opcional"
            conError={Boolean(errors.descripcion)}
            {...register("descripcion")}
          />
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              mutacion.reset();
              onCerrar();
            }}
          >
            Cancelar
          </Button>
          <Button type="submit" variant="primary" cargando={mutacion.isPending}>
            {categoriaEditando ? "Guardar cambios" : "Crear categoria"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

const esquemaProducto = z.object({
  sku: z
    .string()
    .trim()
    .min(2, "Ingresa un SKU valido.")
    .max(50, "Maximo 50 caracteres."),
  nombre: z
    .string()
    .trim()
    .min(2, "Ingresa la descripcion del producto.")
    .max(180, "Maximo 180 caracteres."),
  categoria_id: z.string().min(1, "Selecciona una categoria."),
  unidad_medida: z
    .string()
    .trim()
    .min(1, "Ingresa la unidad de medida.")
    .max(20, "Maximo 20 caracteres."),
  peso_kg: z.coerce.number().min(0, "El peso no puede ser negativo."),
  codigo_barras: z.string().max(80, "Maximo 80 caracteres.").optional(),
  ubicacion_principal_id: z.string().optional(),
  stock_minimo: z.coerce
    .number()
    .min(0, "El stock minimo no puede ser negativo."),
  requiere_vencimiento: z.boolean(),
});

type FormProducto = z.infer<typeof esquemaProducto>;

export function ProductoFormModal({
  abierto,
  productoEditando,
  onCerrar,
}: {
  abierto: boolean;
  productoEditando: Producto | null;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);

  const consultaCategorias = useQuery({
    queryKey: ["inventario", "categorias", "selector"],
    queryFn: () =>
      inventarioService.listarCategorias({
        estado: "activo",
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto,
  });

  const consultaUbicaciones = useQuery({
    queryKey: ["ubicaciones", "selector-activas"],
    queryFn: () =>
      almacenesService.listarUbicaciones({
        estado: "activo",
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormProducto>({
    resolver: zodResolver(esquemaProducto),
    defaultValues: {
      sku: "",
      nombre: "",
      categoria_id: "",
      unidad_medida: "UN",
      peso_kg: 0,
      codigo_barras: "",
      ubicacion_principal_id: "",
      stock_minimo: 0,
      requiere_vencimiento: false,
    },
  });

  useEffect(() => {
    if (abierto) {
      reset({
        sku: productoEditando?.sku ?? "",
        nombre: productoEditando?.nombre ?? "",
        categoria_id: productoEditando?.categoria_id ?? "",
        unidad_medida: productoEditando?.unidad_medida ?? "UN",
        peso_kg: productoEditando ? Number(productoEditando.peso_kg) : 0,
        codigo_barras: productoEditando?.codigo_barras ?? "",
        ubicacion_principal_id: productoEditando?.ubicacion_principal_id ?? "",
        stock_minimo: productoEditando
          ? Number(productoEditando.stock_minimo)
          : 0,
        requiere_vencimiento: productoEditando?.requiere_vencimiento ?? false,
      });
    }
  }, [abierto, productoEditando, reset]);

  const mutacion = useMutation({
    mutationFn: (datos: FormProducto) => {
      const payload = {
        sku: datos.sku.toUpperCase(),
        nombre: datos.nombre,
        categoria_id: datos.categoria_id,
        unidad_medida: datos.unidad_medida.toUpperCase(),
        peso_kg: datos.peso_kg,
        codigo_barras: datos.codigo_barras?.trim() || null,
        ubicacion_principal_id: datos.ubicacion_principal_id || null,
        stock_minimo: datos.stock_minimo,
        requiere_vencimiento: datos.requiere_vencimiento,
      };
      return productoEditando
        ? inventarioService.actualizarProducto(productoEditando.id, payload)
        : inventarioService.crearProducto(payload);
    },
    onSuccess: (guardado) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      notificarExito(
        productoEditando
          ? `Producto ${guardado.sku} actualizado correctamente.`
          : `Producto ${guardado.sku} registrado correctamente.`,
      );
      onCerrar();
    },
  });

  const categorias = consultaCategorias.data?.resultados ?? [];
  const ubicaciones = consultaUbicaciones.data?.resultados ?? [];

  return (
    <Modal
      abierto={abierto}
      titulo={productoEditando ? "Editar producto" : "Registrar producto"}
      subtitulo="Ficha maestra de SKU, peso, unidad de medida y parametrizacion de stock."
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        className="space-y-4"
        onSubmit={handleSubmit((valores) => mutacion.mutate(valores))}
      >
        {mutacion.isError ? (
          <ErrorState
            titulo="No se pudo guardar el producto"
            mensaje={
              mutacion.error instanceof ApiClientError
                ? mutacion.error.message
                : "Verifica los datos ingresados."
            }
          />
        ) : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="prod-sku"
            etiqueta="SKU"
            obligatorio
            error={errors.sku?.message}
          >
            <TextInput
              id="prod-sku"
              placeholder="Ej. SKU-0010"
              className="font-mono uppercase"
              conError={Boolean(errors.sku)}
              {...register("sku")}
            />
          </FormField>

          <FormField
            id="prod-categoria"
            etiqueta="Categoria"
            obligatorio
            error={errors.categoria_id?.message}
          >
            <SelectInput
              id="prod-categoria"
              conError={Boolean(errors.categoria_id)}
              {...register("categoria_id")}
            >
              <option value="">Selecciona categoria...</option>
              {categorias.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.codigo} — {c.nombre}
                </option>
              ))}
            </SelectInput>
          </FormField>
        </div>

        <FormField
          id="prod-nombre"
          etiqueta="Nombre o descripcion"
          obligatorio
          error={errors.nombre?.message}
        >
          <TextInput
            id="prod-nombre"
            placeholder="Descripcion comercial del producto"
            conError={Boolean(errors.nombre)}
            {...register("nombre")}
          />
        </FormField>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <FormField
            id="prod-unidad"
            etiqueta="Unidad de medida"
            obligatorio
            error={errors.unidad_medida?.message}
          >
            <TextInput
              id="prod-unidad"
              placeholder="UN, CJ, KG..."
              className="font-mono uppercase"
              conError={Boolean(errors.unidad_medida)}
              {...register("unidad_medida")}
            />
          </FormField>

          <FormField
            id="prod-peso"
            etiqueta="Peso (kg)"
            error={errors.peso_kg?.message}
          >
            <TextInput
              id="prod-peso"
              type="number"
              step="0.001"
              min="0"
              className="font-mono"
              conError={Boolean(errors.peso_kg)}
              {...register("peso_kg")}
            />
          </FormField>

          <FormField
            id="prod-minimo"
            etiqueta="Stock minimo"
            error={errors.stock_minimo?.message}
          >
            <TextInput
              id="prod-minimo"
              type="number"
              step="0.001"
              min="0"
              className="font-mono"
              conError={Boolean(errors.stock_minimo)}
              {...register("stock_minimo")}
            />
          </FormField>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="prod-barras"
            etiqueta="Codigo de barras"
            error={errors.codigo_barras?.message}
          >
            <TextInput
              id="prod-barras"
              placeholder="Opcional (EAN/UPC)"
              className="font-mono"
              conError={Boolean(errors.codigo_barras)}
              {...register("codigo_barras")}
            />
          </FormField>

          <FormField
            id="prod-ubicacion"
            etiqueta="Ubicacion principal"
            ayuda="Referencia sugerida; el producto puede almacenarse en varias ubicaciones."
            error={errors.ubicacion_principal_id?.message}
          >
            <SelectInput
              id="prod-ubicacion"
              className="font-mono text-xs"
              {...register("ubicacion_principal_id")}
            >
              <option value="">Sin asignar</option>
              {ubicaciones.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.codigo_ubicacion} ({u.almacen_codigo})
                </option>
              ))}
            </SelectInput>
          </FormField>
        </div>

        <label className="flex cursor-pointer items-center gap-2.5 rounded border border-wms-border bg-wms-canvas px-3 py-2.5 text-xs text-wms-ink-900">
          <input
            type="checkbox"
            className="h-4 w-4 rounded border-wms-borderStrong text-wms-navy-900 focus:ring-wms-navy-700"
            {...register("requiere_vencimiento")}
          />
          <span>
            Requiere control de vencimiento (prioriza despacho por FEFO)
          </span>
        </label>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              mutacion.reset();
              onCerrar();
            }}
          >
            Cancelar
          </Button>
          <Button type="submit" variant="primary" cargando={mutacion.isPending}>
            {productoEditando ? "Guardar cambios" : "Registrar producto"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

const esquemaLote = z.object({
  producto_id: z.string().min(1, "Selecciona un producto."),
  codigo_lote: z
    .string()
    .trim()
    .min(2, "Ingresa el codigo de lote.")
    .max(60, "Maximo 60 caracteres."),
  fecha_ingreso: z.string().min(1, "Selecciona la fecha de ingreso."),
  fecha_vencimiento: z.string().optional(),
  estado: z.enum(["DISPONIBLE", "BLOQUEADO", "VENCIDO", "AGOTADO"]),
});

type FormLote = z.infer<typeof esquemaLote>;

export function LoteFormModal({
  abierto,
  loteEditando,
  productoPreseleccionado,
  onCerrar,
}: {
  abierto: boolean;
  loteEditando: Lote | null;
  productoPreseleccionado?: string;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);

  const consultaProductos = useQuery({
    queryKey: ["inventario", "productos", "selector"],
    queryFn: () =>
      inventarioService.listarProductos({
        estado: "activo",
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto && !loteEditando,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormLote>({
    resolver: zodResolver(esquemaLote),
    defaultValues: {
      producto_id: "",
      codigo_lote: "",
      fecha_ingreso: new Date().toISOString().slice(0, 10),
      fecha_vencimiento: "",
      estado: "DISPONIBLE",
    },
  });

  useEffect(() => {
    if (abierto) {
      reset({
        producto_id:
          loteEditando?.producto_id ?? productoPreseleccionado ?? "",
        codigo_lote: loteEditando?.codigo_lote ?? "",
        fecha_ingreso:
          loteEditando?.fecha_ingreso ?? new Date().toISOString().slice(0, 10),
        fecha_vencimiento: loteEditando?.fecha_vencimiento ?? "",
        estado: (loteEditando?.estado as EstadoLote) ?? "DISPONIBLE",
      });
    }
  }, [abierto, loteEditando, productoPreseleccionado, reset]);

  const mutacion = useMutation({
    mutationFn: (datos: FormLote) =>
      loteEditando
        ? inventarioService.actualizarLote(loteEditando.id, {
            fecha_vencimiento: datos.fecha_vencimiento?.trim() || null,
            estado: datos.estado,
          })
        : inventarioService.crearLote({
            producto_id: datos.producto_id,
            codigo_lote: datos.codigo_lote.toUpperCase(),
            fecha_ingreso: datos.fecha_ingreso,
            fecha_vencimiento: datos.fecha_vencimiento?.trim() || null,
            estado: datos.estado,
          }),
    onSuccess: (guardado) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      notificarExito(
        loteEditando
          ? `Lote ${guardado.codigo_lote} actualizado correctamente.`
          : `Lote ${guardado.codigo_lote} registrado correctamente.`,
      );
      onCerrar();
    },
  });

  const productos = consultaProductos.data?.resultados ?? [];

  return (
    <Modal
      abierto={abierto}
      titulo={loteEditando ? "Editar lote" : "Registrar lote"}
      subtitulo="Control de ingreso, fecha de vencimiento y estado de disponibilidad."
      anchoMaximo="md"
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        className="space-y-4"
        onSubmit={handleSubmit((valores) => mutacion.mutate(valores))}
      >
        {mutacion.isError ? (
          <ErrorState
            titulo="No se pudo guardar el lote"
            mensaje={
              mutacion.error instanceof ApiClientError
                ? mutacion.error.message
                : "Verifica los datos ingresados."
            }
          />
        ) : null}

        {loteEditando ? (
          <div className="rounded border border-wms-border bg-wms-canvas px-3 py-2 text-xs">
            <p className="font-mono font-semibold text-wms-navy-900">
              {loteEditando.codigo_lote}
            </p>
            <p className="text-wms-ink-700">
              {loteEditando.producto_sku} — {loteEditando.producto_nombre}
            </p>
          </div>
        ) : (
          <>
            <FormField
              id="lote-producto"
              etiqueta="Producto"
              obligatorio
              error={errors.producto_id?.message}
            >
              <SelectInput
                id="lote-producto"
                conError={Boolean(errors.producto_id)}
                {...register("producto_id")}
              >
                <option value="">Selecciona producto...</option>
                {productos.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} — {p.nombre}
                  </option>
                ))}
              </SelectInput>
            </FormField>

            <FormField
              id="lote-codigo"
              etiqueta="Codigo de lote"
              obligatorio
              error={errors.codigo_lote?.message}
            >
              <TextInput
                id="lote-codigo"
                placeholder="Ej. LOT-2026-001"
                className="font-mono uppercase"
                conError={Boolean(errors.codigo_lote)}
                {...register("codigo_lote")}
              />
            </FormField>

            <FormField
              id="lote-ingreso"
              etiqueta="Fecha de ingreso"
              obligatorio
              error={errors.fecha_ingreso?.message}
            >
              <TextInput
                id="lote-ingreso"
                type="date"
                conError={Boolean(errors.fecha_ingreso)}
                {...register("fecha_ingreso")}
              />
            </FormField>
          </>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="lote-vencimiento"
            etiqueta="Fecha de vencimiento"
            error={errors.fecha_vencimiento?.message}
          >
            <TextInput
              id="lote-vencimiento"
              type="date"
              conError={Boolean(errors.fecha_vencimiento)}
              {...register("fecha_vencimiento")}
            />
          </FormField>

          <FormField
            id="lote-estado"
            etiqueta="Estado"
            obligatorio
            error={errors.estado?.message}
          >
            <SelectInput id="lote-estado" {...register("estado")}>
              <option value="DISPONIBLE">Disponible</option>
              <option value="BLOQUEADO">Bloqueado</option>
              <option value="VENCIDO">Vencido</option>
              <option value="AGOTADO">Agotado</option>
            </SelectInput>
          </FormField>
        </div>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              mutacion.reset();
              onCerrar();
            }}
          >
            Cancelar
          </Button>
          <Button type="submit" variant="primary" cargando={mutacion.isPending}>
            {loteEditando ? "Guardar cambios" : "Registrar lote"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export type OperacionMovimientoModal =
  | "ENTRADA"
  | "SALIDA"
  | "AJUSTE"
  | "TRASLADO";

const esquemaMovimiento = z.object({
  producto_id: z.string().min(1, "Selecciona un producto."),
  lote_id: z.string().optional(),
  ubicacion_origen_id: z.string().optional(),
  ubicacion_destino_id: z.string().optional(),
  tipo_ajuste: z.enum(["AJUSTE_POSITIVO", "AJUSTE_NEGATIVO"]),
  cantidad: z.coerce
    .number()
    .positive("La cantidad debe ser mayor que cero."),
  motivo: z
    .string()
    .trim()
    .min(3, "Indica el motivo del movimiento.")
    .max(255, "Maximo 255 caracteres."),
  referencia_documental: z.string().max(100, "Maximo 100 caracteres.").optional(),
});

type FormMovimiento = z.infer<typeof esquemaMovimiento>;

const TITULOS_OPERACION: Record<
  OperacionMovimientoModal,
  { titulo: string; subtitulo: string; boton: string }
> = {
  ENTRADA: {
    titulo: "Registrar entrada de inventario",
    subtitulo: "Suma existencias en la ubicacion destino con trazabilidad completa.",
    boton: "Confirmar entrada",
  },
  SALIDA: {
    titulo: "Registrar salida de inventario",
    subtitulo: "Descuenta existencias disponibles de la ubicacion origen.",
    boton: "Confirmar salida",
  },
  AJUSTE: {
    titulo: "Registrar ajuste de inventario",
    subtitulo: "Corrige diferencias de conteo fisico mediante movimiento auditado.",
    boton: "Confirmar ajuste",
  },
  TRASLADO: {
    titulo: "Registrar traslado entre ubicaciones",
    subtitulo: "Transfiere existencias de forma atomica entre origen y destino.",
    boton: "Confirmar traslado",
  },
};

export function MovimientoFormModal({
  abierto,
  operacion,
  productoInicial,
  onCerrar,
}: {
  abierto: boolean;
  operacion: OperacionMovimientoModal;
  productoInicial?: string;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setError,
    formState: { errors },
  } = useForm<FormMovimiento>({
    resolver: zodResolver(esquemaMovimiento),
    defaultValues: {
      producto_id: "",
      lote_id: "",
      ubicacion_origen_id: "",
      ubicacion_destino_id: "",
      tipo_ajuste: "AJUSTE_POSITIVO",
      cantidad: 1,
      motivo: "",
      referencia_documental: "",
    },
  });

  const productoSeleccionadoId = watch("producto_id");

  const consultaProductos = useQuery({
    queryKey: ["inventario", "productos", "selector"],
    queryFn: () =>
      inventarioService.listarProductos({
        estado: "activo",
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto,
  });

  const consultaUbicaciones = useQuery({
    queryKey: ["ubicaciones", "selector-activas"],
    queryFn: () =>
      almacenesService.listarUbicaciones({
        estado: "activo",
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto,
  });

  const consultaLotes = useQuery({
    queryKey: ["inventario", "lotes", "por-producto", productoSeleccionadoId],
    queryFn: () =>
      inventarioService.listarLotes({
        producto: productoSeleccionadoId,
        pagina: 1,
        tamano_pagina: 100,
      }),
    enabled: abierto && Boolean(productoSeleccionadoId),
  });

  useEffect(() => {
    if (abierto) {
      reset({
        producto_id: productoInicial ?? "",
        lote_id: "",
        ubicacion_origen_id: "",
        ubicacion_destino_id: "",
        tipo_ajuste: "AJUSTE_POSITIVO",
        cantidad: 1,
        motivo: "",
        referencia_documental: "",
      });
    }
  }, [abierto, operacion, productoInicial, reset]);

  const mutacion = useMutation({
    mutationFn: (datos: FormMovimiento) => {
      const lote_id = datos.lote_id || null;
      const referencia_documental = datos.referencia_documental?.trim() ?? "";

      if (operacion === "ENTRADA") {
        return inventarioService.registrarEntrada({
          producto_id: datos.producto_id,
          ubicacion_destino_id: datos.ubicacion_destino_id ?? "",
          lote_id,
          cantidad: datos.cantidad,
          motivo: datos.motivo,
          referencia_documental,
        });
      }
      if (operacion === "SALIDA") {
        return inventarioService.registrarSalida({
          producto_id: datos.producto_id,
          ubicacion_origen_id: datos.ubicacion_origen_id ?? "",
          lote_id,
          cantidad: datos.cantidad,
          motivo: datos.motivo,
          referencia_documental,
        });
      }
      if (operacion === "AJUSTE") {
        return inventarioService.registrarAjuste({
          producto_id: datos.producto_id,
          ubicacion_id: datos.ubicacion_origen_id ?? "",
          lote_id,
          tipo: datos.tipo_ajuste,
          cantidad: datos.cantidad,
          motivo: datos.motivo,
          referencia_documental,
        });
      }
      return inventarioService.registrarTraslado({
        producto_id: datos.producto_id,
        ubicacion_origen_id: datos.ubicacion_origen_id ?? "",
        ubicacion_destino_id: datos.ubicacion_destino_id ?? "",
        lote_id,
        cantidad: datos.cantidad,
        motivo: datos.motivo,
        referencia_documental,
      });
    },
    onSuccess: (mov) => {
      void queryClient.invalidateQueries({ queryKey: ["inventario"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["ubicaciones"] });
      notificarExito(
        `Movimiento ${mov.tipo.toLowerCase()} de ${mov.cantidad} und. (${mov.producto_sku}) registrado correctamente.`,
      );
      onCerrar();
    },
  });

  const productos = consultaProductos.data?.resultados ?? [];
  const ubicaciones = consultaUbicaciones.data?.resultados ?? [];
  const lotes = consultaLotes.data?.resultados ?? [];
  const productoActivo = productos.find((p) => p.id === productoSeleccionadoId);

  const alEnviar = (datos: FormMovimiento) => {
    if (
      (operacion === "SALIDA" ||
        operacion === "AJUSTE" ||
        operacion === "TRASLADO") &&
      !datos.ubicacion_origen_id
    ) {
      setError("ubicacion_origen_id", {
        message: "Selecciona una ubicacion.",
      });
      return;
    }
    if (
      (operacion === "ENTRADA" || operacion === "TRASLADO") &&
      !datos.ubicacion_destino_id
    ) {
      setError("ubicacion_destino_id", {
        message: "Selecciona una ubicacion destino.",
      });
      return;
    }
    if (
      operacion === "TRASLADO" &&
      datos.ubicacion_origen_id === datos.ubicacion_destino_id
    ) {
      setError("ubicacion_destino_id", {
        message: "La ubicacion destino debe ser distinta al origen.",
      });
      return;
    }
    if (productoActivo?.requiere_vencimiento && !datos.lote_id) {
      setError("lote_id", {
        message: "Este producto requiere seleccionar un lote con vencimiento.",
      });
      return;
    }
    mutacion.mutate(datos);
  };

  const info = TITULOS_OPERACION[operacion];

  return (
    <Modal
      abierto={abierto}
      titulo={info.titulo}
      subtitulo={info.subtitulo}
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form className="space-y-4" onSubmit={handleSubmit(alEnviar)}>
        {mutacion.isError ? (
          <ErrorState
            titulo="No se pudo registrar el movimiento"
            mensaje={
              mutacion.error instanceof ApiClientError
                ? mutacion.error.message
                : "Verifica existencias y datos ingresados."
            }
          />
        ) : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="mov-producto"
            etiqueta="Producto"
            obligatorio
            error={errors.producto_id?.message}
          >
            <SelectInput
              id="mov-producto"
              conError={Boolean(errors.producto_id)}
              {...register("producto_id")}
            >
              <option value="">Selecciona producto...</option>
              {productos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.nombre}
                </option>
              ))}
            </SelectInput>
          </FormField>

          <FormField
            id="mov-lote"
            etiqueta="Lote"
            obligatorio={Boolean(productoActivo?.requiere_vencimiento)}
            error={errors.lote_id?.message}
            ayuda={
              productoActivo?.requiere_vencimiento
                ? "Obligatorio: producto con control de vencimiento (FEFO)."
                : "Opcional si el producto no se controla por lotes."
            }
          >
            <SelectInput
              id="mov-lote"
              disabled={!productoSeleccionadoId}
              conError={Boolean(errors.lote_id)}
              {...register("lote_id")}
            >
              <option value="">Sin lote especifico</option>
              {lotes.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.codigo_lote}
                  {l.fecha_vencimiento ? ` (Vence ${l.fecha_vencimiento})` : ""}
                </option>
              ))}
            </SelectInput>
          </FormField>
        </div>

        {operacion === "AJUSTE" ? (
          <FormField
            id="mov-tipo-ajuste"
            etiqueta="Tipo de ajuste"
            obligatorio
          >
            <SelectInput id="mov-tipo-ajuste" {...register("tipo_ajuste")}>
              <option value="AJUSTE_POSITIVO">Ajuste positivo (+)</option>
              <option value="AJUSTE_NEGATIVO">Ajuste negativo (-)</option>
            </SelectInput>
          </FormField>
        ) : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {operacion === "SALIDA" ||
          operacion === "AJUSTE" ||
          operacion === "TRASLADO" ? (
            <FormField
              id="mov-origen"
              etiqueta={
                operacion === "AJUSTE" ? "Ubicacion" : "Ubicacion origen"
              }
              obligatorio
              error={errors.ubicacion_origen_id?.message}
            >
              <SelectInput
                id="mov-origen"
                className="font-mono text-xs"
                conError={Boolean(errors.ubicacion_origen_id)}
                {...register("ubicacion_origen_id")}
              >
                <option value="">Selecciona ubicacion...</option>
                {ubicaciones.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.codigo_ubicacion} ({u.almacen_codigo})
                  </option>
                ))}
              </SelectInput>
            </FormField>
          ) : null}

          {operacion === "ENTRADA" || operacion === "TRASLADO" ? (
            <FormField
              id="mov-destino"
              etiqueta="Ubicacion destino"
              obligatorio
              error={errors.ubicacion_destino_id?.message}
            >
              <SelectInput
                id="mov-destino"
                className="font-mono text-xs"
                conError={Boolean(errors.ubicacion_destino_id)}
                {...register("ubicacion_destino_id")}
              >
                <option value="">Selecciona ubicacion...</option>
                {ubicaciones.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.codigo_ubicacion} ({u.almacen_codigo})
                  </option>
                ))}
              </SelectInput>
            </FormField>
          ) : null}

          <FormField
            id="mov-cantidad"
            etiqueta="Cantidad"
            obligatorio
            error={errors.cantidad?.message}
          >
            <TextInput
              id="mov-cantidad"
              type="number"
              step="0.001"
              min="0.001"
              className="font-mono"
              conError={Boolean(errors.cantidad)}
              {...register("cantidad")}
            />
          </FormField>
        </div>

        <FormField
          id="mov-motivo"
          etiqueta="Motivo"
          obligatorio
          error={errors.motivo?.message}
        >
          <TextInput
            id="mov-motivo"
            placeholder="Describe la causa operativa del movimiento"
            conError={Boolean(errors.motivo)}
            {...register("motivo")}
          />
        </FormField>

        <FormField
          id="mov-referencia"
          etiqueta="Referencia documental"
          error={errors.referencia_documental?.message}
        >
          <TextInput
            id="mov-referencia"
            placeholder="Opcional: factura, remision, orden de compra..."
            className="font-mono"
            conError={Boolean(errors.referencia_documental)}
            {...register("referencia_documental")}
          />
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              mutacion.reset();
              onCerrar();
            }}
          >
            Cancelar
          </Button>
          <Button type="submit" variant="primary" cargando={mutacion.isPending}>
            {info.boton}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
