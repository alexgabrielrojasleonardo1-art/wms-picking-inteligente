export interface LineaTareaPicking {
  id: string;
  orden_id: string;
  numero_orden: string;
  linea_orden_id: string;
  sku: string;
  producto_nombre: string;
  lote: string | null;
  cantidad_solicitada: string;
  cantidad_asignada: string;
  cantidad_confirmada: string;
  confirmada: boolean;
  observacion: string;
}

export interface ParadaPicking {
  id: string;
  secuencia: number;
  ubicacion_id: string;
  codigo_ubicacion: string;
  distancia_desde_anterior_m: number;
  lineas: LineaTareaPicking[];
}

export interface TareaPicking {
  id: string;
  orden_id: string;
  numero_orden: string;
  ordenes: Array<{ id: string; numero: string }>;
  operario_id: string;
  operario_nombre: string;
  zona_id: string | null;
  zona_codigo: string | null;
  estado: "ASIGNADA" | "EN_CURSO" | "COMPLETADA" | "CANCELADA";
  distancia_basica_m: number;
  distancia_planificada_m: number;
  algoritmo_ruta: string;
  faltan_unidades: string;
  iniciada_en: string | null;
  completada_en: string | null;
  paradas: ParadaPicking[];
}

export interface ConsolidacionZona {
  tarea_id: string;
  zona_id: string | null;
  zona_codigo: string | null;
  operario_nombre: string;
  estado: TareaPicking["estado"];
  unidades_asignadas: string;
  unidades_confirmadas: string;
  lineas_totales: number;
  lineas_confirmadas: number;
}

export interface ConsolidacionOrden {
  orden_id: string;
  numero: string;
  cliente_nombre: string;
  estado: string;
  unidades_solicitadas: string;
  unidades_atendidas: string;
  unidades_en_picking: string;
  unidades_faltantes_asignar: string;
  tareas_totales: number;
  tareas_completadas: number;
  tareas_activas: number;
  listo_para_despacho: boolean;
  despacho_numero: string | null;
  despacho_estado: string | null;
  tareas_zonales: ConsolidacionZona[];
}
