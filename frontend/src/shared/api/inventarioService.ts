import { httpClient } from "@/shared/api/httpClient";
import type {
  AlertaStock,
  Categoria,
  EstadoLote,
  EstadoUbicacionMapa,
  Lote,
  MovimientoInventario,
  Producto,
  ResumenInventario,
  StockDetallado,
  TipoMovimiento,
} from "@/shared/types/inventario";
import type { ListadoPaginado } from "@/shared/types/sistema";

export const inventarioService = {
  async obtenerResumen(dias = 30): Promise<ResumenInventario> {
    const { data } = await httpClient.get<ResumenInventario>(
      "/inventario/resumen/",
      { params: { dias } },
    );
    return data;
  },

  async obtenerAlertas(): Promise<AlertaStock[]> {
    const { data } = await httpClient.get<AlertaStock[]>("/inventario/alertas/");
    return data;
  },

  async obtenerProximosVencer(dias = 30): Promise<Lote[]> {
    const { data } = await httpClient.get<Lote[]>(
      "/inventario/proximos-vencer/",
      { params: { dias } },
    );
    return data;
  },

  async obtenerEstadosMapa(
    almacenId?: string,
  ): Promise<Record<string, EstadoUbicacionMapa>> {
    const { data } = await httpClient.get<Record<string, EstadoUbicacionMapa>>(
      "/inventario/mapa-ubicaciones/",
      { params: almacenId ? { almacen: almacenId } : undefined },
    );
    return data;
  },

  async listarCategorias(params?: {
    busqueda?: string;
    estado?: "activo" | "inactivo" | "";
    pagina?: number;
    tamano_pagina?: number;
  }): Promise<ListadoPaginado<Categoria>> {
    const { data } = await httpClient.get<ListadoPaginado<Categoria>>(
      "/inventario/categorias/",
      {
        params: {
          pagina: params?.pagina ?? 1,
          tamano_pagina: params?.tamano_pagina ?? 50,
          busqueda: params?.busqueda || undefined,
          estado: params?.estado || undefined,
        },
      },
    );
    return data;
  },

  async crearCategoria(payload: {
    nombre: string;
    codigo: string;
    descripcion?: string;
  }): Promise<Categoria> {
    const { data } = await httpClient.post<Categoria>(
      "/inventario/categorias/",
      payload,
    );
    return data;
  },

  async actualizarCategoria(
    id: string,
    payload: { nombre?: string; codigo?: string; descripcion?: string },
  ): Promise<Categoria> {
    const { data } = await httpClient.patch<Categoria>(
      `/inventario/categorias/${id}/`,
      payload,
    );
    return data;
  },

  async activarCategoria(id: string): Promise<Categoria> {
    const { data } = await httpClient.post<Categoria>(
      `/inventario/categorias/${id}/activar/`,
    );
    return data;
  },

  async desactivarCategoria(id: string): Promise<Categoria> {
    const { data } = await httpClient.post<Categoria>(
      `/inventario/categorias/${id}/desactivar/`,
    );
    return data;
  },

  async listarProductos(params?: {
    busqueda?: string;
    categoria?: string;
    estado?: "activo" | "inactivo" | "";
    pagina?: number;
    tamano_pagina?: number;
  }): Promise<ListadoPaginado<Producto>> {
    const { data } = await httpClient.get<ListadoPaginado<Producto>>(
      "/inventario/productos/",
      {
        params: {
          pagina: params?.pagina ?? 1,
          tamano_pagina: params?.tamano_pagina ?? 15,
          busqueda: params?.busqueda || undefined,
          categoria: params?.categoria || undefined,
          estado: params?.estado || undefined,
        },
      },
    );
    return data;
  },

  async obtenerProducto(id: string): Promise<Producto> {
    const { data } = await httpClient.get<Producto>(`/inventario/productos/${id}/`);
    return data;
  },

  async obtenerExistenciasProducto(id: string): Promise<StockDetallado[]> {
    const { data } = await httpClient.get<StockDetallado[]>(
      `/inventario/productos/${id}/existencias/`,
    );
    return data;
  },

  async crearProducto(payload: {
    sku: string;
    nombre: string;
    categoria_id: string;
    unidad_medida: string;
    peso_kg: number;
    codigo_barras?: string | null;
    ubicacion_principal_id?: string | null;
    stock_minimo: number;
    requiere_vencimiento: boolean;
  }): Promise<Producto> {
    const { data } = await httpClient.post<Producto>(
      "/inventario/productos/",
      payload,
    );
    return data;
  },

  async actualizarProducto(
    id: string,
    payload: Partial<{
      sku: string;
      nombre: string;
      categoria_id: string;
      unidad_medida: string;
      peso_kg: number;
      codigo_barras: string | null;
      ubicacion_principal_id: string | null;
      stock_minimo: number;
      requiere_vencimiento: boolean;
    }>,
  ): Promise<Producto> {
    const { data } = await httpClient.patch<Producto>(
      `/inventario/productos/${id}/`,
      payload,
    );
    return data;
  },

  async activarProducto(id: string): Promise<Producto> {
    const { data } = await httpClient.post<Producto>(
      `/inventario/productos/${id}/activar/`,
    );
    return data;
  },

  async desactivarProducto(id: string): Promise<Producto> {
    const { data } = await httpClient.post<Producto>(
      `/inventario/productos/${id}/desactivar/`,
    );
    return data;
  },

  async listarLotes(params?: {
    producto?: string;
    estado?: EstadoLote | "";
    busqueda?: string;
    proximos_dias?: number;
    pagina?: number;
    tamano_pagina?: number;
  }): Promise<ListadoPaginado<Lote>> {
    const { data } = await httpClient.get<ListadoPaginado<Lote>>(
      "/inventario/lotes/",
      {
        params: {
          pagina: params?.pagina ?? 1,
          tamano_pagina: params?.tamano_pagina ?? 20,
          producto: params?.producto || undefined,
          estado: params?.estado || undefined,
          busqueda: params?.busqueda || undefined,
          proximos_dias: params?.proximos_dias || undefined,
        },
      },
    );
    return data;
  },

  async crearLote(payload: {
    producto_id: string;
    codigo_lote: string;
    fecha_ingreso: string;
    fecha_vencimiento?: string | null;
    estado?: EstadoLote;
  }): Promise<Lote> {
    const { data } = await httpClient.post<Lote>("/inventario/lotes/", payload);
    return data;
  },

  async actualizarLote(
    id: string,
    payload: { estado?: EstadoLote; fecha_vencimiento?: string | null },
  ): Promise<Lote> {
    const { data } = await httpClient.patch<Lote>(
      `/inventario/lotes/${id}/`,
      payload,
    );
    return data;
  },

  async listarExistencias(params?: {
    busqueda?: string;
    almacen?: string;
    pasillo?: string;
    estante?: string;
    nivel?: number | "";
    solo_con_stock?: boolean;
    pagina?: number;
    tamano_pagina?: number;
  }): Promise<ListadoPaginado<StockDetallado>> {
    const { data } = await httpClient.get<ListadoPaginado<StockDetallado>>(
      "/inventario/existencias/",
      {
        params: {
          pagina: params?.pagina ?? 1,
          tamano_pagina: params?.tamano_pagina ?? 20,
          busqueda: params?.busqueda || undefined,
          almacen: params?.almacen || undefined,
          pasillo: params?.pasillo || undefined,
          estante: params?.estante || undefined,
          nivel: params?.nivel !== "" ? params?.nivel : undefined,
          solo_con_stock: params?.solo_con_stock ? "true" : undefined,
        },
      },
    );
    return data;
  },

  async obtenerExistenciasUbicacion(
    ubicacionId: string,
  ): Promise<StockDetallado[]> {
    const { data } = await httpClient.get<StockDetallado[]>(
      `/inventario/ubicaciones/${ubicacionId}/existencias/`,
    );
    return data;
  },

  async listarMovimientos(params?: {
    busqueda?: string;
    tipo?: TipoMovimiento | "";
    producto?: string;
    fecha_desde?: string;
    fecha_hasta?: string;
    pagina?: number;
    tamano_pagina?: number;
  }): Promise<ListadoPaginado<MovimientoInventario>> {
    const { data } = await httpClient.get<ListadoPaginado<MovimientoInventario>>(
      "/inventario/movimientos/",
      {
        params: {
          pagina: params?.pagina ?? 1,
          tamano_pagina: params?.tamano_pagina ?? 20,
          busqueda: params?.busqueda || undefined,
          tipo: params?.tipo || undefined,
          producto: params?.producto || undefined,
          fecha_desde: params?.fecha_desde || undefined,
          fecha_hasta: params?.fecha_hasta || undefined,
        },
      },
    );
    return data;
  },

  async registrarEntrada(
    payload: {
      producto_id: string;
      ubicacion_destino_id: string;
      lote_id?: string | null;
      cantidad: number;
      motivo: string;
      referencia_documental?: string;
    },
    idempotencyKey?: string,
  ): Promise<MovimientoInventario> {
    const clave =
      idempotencyKey ??
      (typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : undefined);
    const { data } = await httpClient.post<MovimientoInventario>(
      "/inventario/movimientos/entrada/",
      payload,
      clave ? { headers: { "Idempotency-Key": clave } } : undefined,
    );
    return data;
  },

  async registrarSalida(
    payload: {
      producto_id: string;
      ubicacion_origen_id: string;
      lote_id?: string | null;
      cantidad: number;
      motivo: string;
      referencia_documental?: string;
    },
    idempotencyKey?: string,
  ): Promise<MovimientoInventario> {
    const clave =
      idempotencyKey ??
      (typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : undefined);
    const { data } = await httpClient.post<MovimientoInventario>(
      "/inventario/movimientos/salida/",
      payload,
      clave ? { headers: { "Idempotency-Key": clave } } : undefined,
    );
    return data;
  },

  async registrarAjuste(
    payload: {
      producto_id: string;
      ubicacion_id: string;
      lote_id?: string | null;
      tipo: "AJUSTE_POSITIVO" | "AJUSTE_NEGATIVO";
      cantidad: number;
      motivo: string;
      referencia_documental?: string;
    },
    idempotencyKey?: string,
  ): Promise<MovimientoInventario> {
    const clave =
      idempotencyKey ??
      (typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : undefined);
    const { data } = await httpClient.post<MovimientoInventario>(
      "/inventario/movimientos/ajuste/",
      payload,
      clave ? { headers: { "Idempotency-Key": clave } } : undefined,
    );
    return data;
  },

  async registrarTraslado(
    payload: {
      producto_id: string;
      ubicacion_origen_id: string;
      ubicacion_destino_id: string;
      lote_id?: string | null;
      cantidad: number;
      motivo: string;
      referencia_documental?: string;
    },
    idempotencyKey?: string,
  ): Promise<MovimientoInventario> {
    const clave =
      idempotencyKey ??
      (typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : undefined);
    const { data } = await httpClient.post<MovimientoInventario>(
      "/inventario/movimientos/traslado/",
      payload,
      clave ? { headers: { "Idempotency-Key": clave } } : undefined,
    );
    return data;
  },
};
