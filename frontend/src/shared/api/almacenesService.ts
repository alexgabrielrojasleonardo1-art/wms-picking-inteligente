import { httpClient } from "@/shared/api/httpClient";
import type {
  Almacen,
  Pasillo,
  ResumenAlmacen,
  Ubicacion,
} from "@/shared/types/almacenes";
import type { ListadoPaginado } from "@/shared/types/sistema";

export interface ListarAlmacenesParams {
  busqueda?: string;
  estado?: "activo" | "inactivo" | "";
  pagina?: number;
  tamano_pagina?: number;
}

export interface GuardarAlmacenPayload {
  nombre: string;
  codigo: string;
  descripcion?: string;
  direccion?: string;
  responsable?: string;
  observaciones?: string;
  num_pasillos: number;
  num_niveles: number;
  activo?: boolean;
}

export interface GuardarPasilloPayload {
  codigo: string;
  nombre?: string;
  orden_secuencia: number;
  activo?: boolean;
}

export interface ListarUbicacionesParams {
  almacen?: string;
  pasillo?: string;
  estante?: string;
  nivel?: number | "";
  estado?: "activo" | "inactivo" | "";
  busqueda?: string;
  pagina?: number;
  tamano_pagina?: number;
}

export interface CrearUbicacionPayload {
  almacen_id: string;
  pasillo_id: string;
  estante: string;
  nivel: number;
  codigo_ubicacion?: string;
  activo?: boolean;
}

export interface ActualizarUbicacionPayload {
  pasillo_id?: string;
  estante?: string;
  nivel?: number;
  codigo_ubicacion?: string;
}

export interface ZonaOperativa { id: string; codigo: string; nombre: string; activa: boolean; ubicaciones: number }

export const almacenesService = {
  async listarZonas(almacenId: string): Promise<ZonaOperativa[]> {
    const { data } = await httpClient.get<ZonaOperativa[]>(`/almacenes/${almacenId}/zonas/`);
    return data;
  },
  async crearZona(almacenId: string, payload: { codigo: string; nombre: string }): Promise<ZonaOperativa> {
    const { data } = await httpClient.post<ZonaOperativa>(`/almacenes/${almacenId}/zonas/`, payload);
    return data;
  },
  async asignarZonaUbicacion(ubicacionId: string, zonaId: string | null): Promise<{ ubicacion_id: string; zona_id: string | null; zona_codigo: string | null }> {
    const { data } = await httpClient.patch<{ ubicacion_id: string; zona_id: string | null; zona_codigo: string | null }>(
      `/almacenes/ubicaciones/${ubicacionId}/zona/`,
      { zona_id: zonaId },
    );
    return data;
  },
  async listar(params: ListarAlmacenesParams): Promise<ListadoPaginado<Almacen>> {
    const query: Record<string, string | number> = {
      pagina: params.pagina ?? 1,
      tamano_pagina: params.tamano_pagina ?? 10,
    };
    if (params.busqueda?.trim()) {
      query.busqueda = params.busqueda.trim();
    }
    if (params.estado) {
      query.estado = params.estado;
    }
    const { data } = await httpClient.get<ListadoPaginado<Almacen>>("/almacenes/", {
      params: query,
    });
    return data;
  },

  async obtener(id: string): Promise<Almacen> {
    const { data } = await httpClient.get<Almacen>(`/almacenes/${id}/`);
    return data;
  },

  async obtenerResumen(id: string): Promise<ResumenAlmacen> {
    const { data } = await httpClient.get<ResumenAlmacen>(`/almacenes/${id}/resumen/`);
    return data;
  },

  async crear(payload: GuardarAlmacenPayload): Promise<Almacen> {
    const { data } = await httpClient.post<Almacen>("/almacenes/", payload);
    return data;
  },

  async actualizar(id: string, payload: Partial<GuardarAlmacenPayload>): Promise<Almacen> {
    const { data } = await httpClient.patch<Almacen>(`/almacenes/${id}/`, payload);
    return data;
  },

  async activar(id: string): Promise<Almacen> {
    const { data } = await httpClient.post<Almacen>(`/almacenes/${id}/activar/`);
    return data;
  },

  async desactivar(id: string): Promise<Almacen> {
    const { data } = await httpClient.post<Almacen>(`/almacenes/${id}/desactivar/`);
    return data;
  },

  async listarPasillos(almacenId: string): Promise<Pasillo[]> {
    const { data } = await httpClient.get<Pasillo[]>(`/almacenes/${almacenId}/pasillos/`);
    return data;
  },

  async crearPasillo(almacenId: string, payload: GuardarPasilloPayload): Promise<Pasillo> {
    const { data } = await httpClient.post<Pasillo>(
      `/almacenes/${almacenId}/pasillos/`,
      payload,
    );
    return data;
  },

  async actualizarPasillo(
    pasilloId: string,
    payload: Partial<GuardarPasilloPayload>,
  ): Promise<Pasillo> {
    const { data } = await httpClient.patch<Pasillo>(`/pasillos/${pasilloId}/`, payload);
    return data;
  },

  async activarPasillo(pasilloId: string): Promise<Pasillo> {
    const { data } = await httpClient.post<Pasillo>(`/pasillos/${pasilloId}/activar/`);
    return data;
  },

  async desactivarPasillo(pasilloId: string): Promise<Pasillo> {
    const { data } = await httpClient.post<Pasillo>(`/pasillos/${pasilloId}/desactivar/`);
    return data;
  },

  async listarUbicaciones(
    params: ListarUbicacionesParams,
  ): Promise<ListadoPaginado<Ubicacion>> {
    const query: Record<string, string | number> = {
      pagina: params.pagina ?? 1,
      tamano_pagina: params.tamano_pagina ?? 50,
    };
    if (params.almacen) query.almacen = params.almacen;
    if (params.pasillo) query.pasillo = params.pasillo;
    if (params.estante?.trim()) query.estante = params.estante.trim();
    if (params.nivel !== "" && params.nivel !== undefined) query.nivel = params.nivel;
    if (params.estado) query.estado = params.estado;
    if (params.busqueda?.trim()) query.busqueda = params.busqueda.trim();
    const { data } = await httpClient.get<ListadoPaginado<Ubicacion>>("/ubicaciones/", {
      params: query,
    });
    return data;
  },

  async buscarUbicaciones(codigo: string, almacenId?: string): Promise<Ubicacion[]> {
    const params: Record<string, string> = { codigo: codigo.trim() };
    if (almacenId) params.almacen = almacenId;
    const { data } = await httpClient.get<Ubicacion[]>("/ubicaciones/buscar/", { params });
    return data;
  },

  async crearUbicacion(payload: CrearUbicacionPayload): Promise<Ubicacion> {
    const { data } = await httpClient.post<Ubicacion>("/ubicaciones/", payload);
    return data;
  },

  async actualizarUbicacion(
    id: string,
    payload: ActualizarUbicacionPayload,
  ): Promise<Ubicacion> {
    const { data } = await httpClient.patch<Ubicacion>(`/ubicaciones/${id}/`, payload);
    return data;
  },

  async activarUbicacion(id: string): Promise<Ubicacion> {
    const { data } = await httpClient.post<Ubicacion>(`/ubicaciones/${id}/activar/`);
    return data;
  },

  async desactivarUbicacion(id: string): Promise<Ubicacion> {
    const { data } = await httpClient.post<Ubicacion>(`/ubicaciones/${id}/desactivar/`);
    return data;
  },
};
