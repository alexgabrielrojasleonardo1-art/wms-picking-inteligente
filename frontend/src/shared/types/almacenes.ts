export interface Almacen {
  id: string;
  codigo: string;
  nombre: string;
  descripcion: string;
  direccion: string;
  responsable: string;
  observaciones: string;
  num_pasillos: number;
  num_niveles: number;
  activo: boolean;
  total_pasillos: number;
  total_ubicaciones: number;
  creado_en: string;
  actualizado_en: string;
  creado_por_id: string | null;
}

export interface Pasillo {
  id: string;
  almacen_id: string;
  almacen_codigo: string;
  codigo: string;
  nombre: string;
  orden_secuencia: number;
  activo: boolean;
  total_ubicaciones: number;
  creado_en: string;
  actualizado_en: string;
}

export type EstadoInventarioUbicacion = "no_determinado";

export interface Ubicacion {
  id: string;
  almacen_id: string;
  almacen_codigo: string;
  pasillo_id: string;
  pasillo_codigo: string;
  estante: string;
  nivel: number;
  codigo_ubicacion: string;
  activo: boolean;
  estado_inventario: EstadoInventarioUbicacion;
  zona_id?: string | null;
  zona_codigo?: string | null;
  creado_en: string;
  actualizado_en: string;
  creado_por_id: string | null;
}

export interface DistribucionPasillo {
  pasillo_id: string;
  codigo: string;
  nombre: string;
  orden_secuencia: number;
  activo: boolean;
  ubicaciones_total: number;
  ubicaciones_activas: number;
  estantes_distintos: number;
}

export interface ResumenAlmacen {
  almacen: Almacen;
  pasillos_total: number;
  pasillos_activos: number;
  ubicaciones_total: number;
  ubicaciones_activas: number;
  ubicaciones_inactivas: number;
  estantes: string[];
  niveles: number[];
  distribucion_pasillos: DistribucionPasillo[];
  estado_inventario: EstadoInventarioUbicacion;
}
