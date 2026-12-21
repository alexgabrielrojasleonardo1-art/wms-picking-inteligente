export type EstadoLote = "DISPONIBLE" | "BLOQUEADO" | "VENCIDO" | "AGOTADO";

export type TipoMovimiento =
  | "ENTRADA"
  | "SALIDA"
  | "AJUSTE_POSITIVO"
  | "AJUSTE_NEGATIVO"
  | "TRASLADO";

export type EstadoStockProducto = "DISPONIBLE" | "STOCK_BAJO" | "AGOTADO";

export interface Categoria {
  id: string;
  codigo: string;
  nombre: string;
  descripcion: string;
  activo: boolean;
  productos_activos: number;
  creado_en: string;
  actualizado_en: string;
}

export interface Producto {
  id: string;
  sku: string;
  nombre: string;
  categoria_id: string;
  categoria_nombre: string;
  unidad_medida: string;
  peso_kg: string;
  codigo_barras: string | null;
  ubicacion_principal_id: string | null;
  ubicacion_principal_codigo: string | null;
  stock_minimo: string;
  requiere_vencimiento: boolean;
  activo: boolean;
  cantidad_disponible: string;
  cantidad_reservada: string;
  cantidad_bloqueada: string;
  estado_stock: EstadoStockProducto;
  creado_en: string;
  actualizado_en: string;
}

export interface Lote {
  id: string;
  producto_id: string;
  producto_sku: string;
  producto_nombre: string;
  codigo_lote: string;
  fecha_ingreso: string;
  fecha_vencimiento: string | null;
  estado: EstadoLote;
  proximo_a_vencer: boolean;
  vencido: boolean;
  creado_en: string;
}

export interface StockDetallado {
  stock_id: string;
  producto_id: string;
  sku: string;
  producto_nombre: string;
  unidad_medida: string;
  peso_kg: string;
  stock_minimo: string;
  almacen_id: string;
  almacen_codigo: string;
  almacen_nombre: string;
  pasillo_id: string;
  pasillo_codigo: string;
  orden_pasillo: number;
  estante: string;
  nivel: number;
  ubicacion_id: string;
  codigo_ubicacion: string;
  ubicacion_activa: boolean;
  lote_id: string | null;
  codigo_lote: string | null;
  fecha_ingreso_lote: string | null;
  fecha_vencimiento_lote: string | null;
  estado_lote: string | null;
  cantidad_disponible: string;
  cantidad_reservada: string;
  cantidad_bloqueada: string;
  cantidad_total: string;
  actualizado_en: string;
}

export interface MovimientoInventario {
  id: string;
  producto_id: string;
  producto_sku: string;
  producto_nombre: string;
  lote_id: string | null;
  lote_codigo: string | null;
  ubicacion_origen_id: string | null;
  ubicacion_origen_codigo: string | null;
  ubicacion_destino_id: string | null;
  ubicacion_destino_codigo: string | null;
  tipo: TipoMovimiento;
  cantidad: string;
  fecha: string;
  usuario_id: string;
  usuario_username: string;
  usuario_nombre: string;
  motivo: string;
  referencia_documental: string;
}

export interface AlertaStock {
  producto_id: string;
  sku: string;
  nombre: string;
  categoria_nombre: string;
  stock_minimo: string;
  cantidad_disponible_total: string;
  cantidad_reservada_total: string;
  cantidad_bloqueada_total: string;
  tipo_alerta: "AGOTADO" | "STOCK_BAJO";
}

export interface ResumenInventario {
  productos_activos: number;
  existencias_disponibles: string;
  existencias_reservadas: string;
  existencias_bloqueadas: string;
  productos_stock_bajo: number;
  productos_agotados: number;
  lotes_proximos_vencer: number;
  total_movimientos: number;
}

export interface EstadoUbicacionMapa {
  estado_inventario: "disponible" | "stock_bajo" | "agotado";
  cantidad_disponible: string;
  cantidad_reservada: string;
  cantidad_bloqueada: string;
  items_registrados: number;
}

export interface DashboardResumenResponse {
  rol: "ADMINISTRADOR" | "SUPERVISOR" | "OPERARIO";
  usuario_nombre: string;
  almacenes?: {
    total: number;
    activos: number;
    pasillos_activos: number;
    ubicaciones_activas: number;
    ubicaciones_total: number;
  };
  inventario?: ResumenInventario;
  alertas_destacadas?: AlertaStock[];
  ultimos_movimientos?: Array<{
    id: string;
    tipo: TipoMovimiento;
    producto_sku: string;
    producto_nombre: string;
    cantidad: string;
    fecha: string;
    usuario_nombre: string;
    ubicacion_origen_codigo: string | null;
    ubicacion_destino_codigo: string | null;
  }>;
  operarios_activos?: number;
  operacion?: {
    ordenes_pendientes: number;
    picking_en_ejecucion: number;
    recepciones_pendientes: number;
    despachos_preparados: number;
  };
  usuarios?: {
    total: number;
    activos: number;
    inactivos: number;
  };
  actividad_reciente?: Array<{
    id: string;
    entidad: string;
    accion: string;
    creado_en: string;
    detalles: Record<string, unknown>;
  }>;
}
