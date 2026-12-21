export interface ProductividadOperario {
  operario_id: string;
  usuario: string;
  nombre: string;
  tareas_completadas: number;
  ordenes_completadas: number;
  tiempo_promedio_segundos: number;
  distancia_promedio_m: number;
  lineas_pickeadas: number;
  unidades_pickeadas: number;
  precision_porcentaje: number;
}

export interface ProductividadResumen {
  fecha_inicio: string;
  fecha_fin: string;
  tareas_completadas: number;
  ordenes_completadas: number;
  tiempo_promedio_segundos: number;
  distancia_promedio_m: number;
  lineas_pickeadas: number;
  unidades_pickeadas: number;
  precision_porcentaje: number;
  diario: Array<{ fecha: string; tareas: number; ordenes: number }>;
  semanal: Array<{ semana: string; tareas: number; ordenes: number }>;
  operarios?: ProductividadOperario[];
}
