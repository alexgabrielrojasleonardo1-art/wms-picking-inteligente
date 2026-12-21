export type EstadoServicio = "operativo" | "degradado" | "no_disponible";

export type RolUsuario = "ADMINISTRADOR" | "SUPERVISOR" | "OPERARIO";

export interface DependenciaSalud {
  nombre: string;
  estado: EstadoServicio;
  critico: boolean;
  detalle: string;
}

export interface SaludSistemaResponse {
  aplicacion: string;
  version: string;
  entorno: string;
  estado: EstadoServicio;
  marca_tiempo: string;
  dependencias: DependenciaSalud[];
}

export interface ModuloSistema {
  clave: string;
  nombre: string;
  descripcion: string;
  estado_implementacion: string;
  ruta_api: string;
  ruta_frontend: string;
}

export interface CatalogoModulosResponse {
  total: number;
  modulos: ModuloSistema[];
}

export interface RolInfo {
  id: string;
  codigo: RolUsuario;
  nombre: string;
  descripcion: string;
  permisos: string[];
  activo: boolean;
}

export interface Usuario {
  id: string;
  username: string;
  nombres: string;
  apellidos: string;
  nombre_completo: string;
  correo: string;
  telefono: string | null;
  rol: RolInfo;
  activo: boolean;
  ultimo_acceso: string | null;
  creado_en: string;
  actualizado_en: string;
}

export interface ListadoPaginado<T> {
  total: number;
  pagina: number;
  tamano_pagina: number;
  total_paginas: number;
  resultados: T[];
}

export interface LoginResponse {
  access: string;
  refresh?: string;
  usuario: Usuario;
}

export interface RefreshResponse {
  access: string;
  refresh?: string;
}

export interface ApiErrorEnvelope {
  error?: {
    codigo: string;
    mensaje: string;
    detalles?: Record<string, unknown>;
  };
  detail?: string;
}
