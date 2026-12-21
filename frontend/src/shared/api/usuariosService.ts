import { httpClient } from "@/shared/api/httpClient";
import type {
  ListadoPaginado,
  RolInfo,
  RolUsuario,
  Usuario,
} from "@/shared/types/sistema";

export interface ParametrosListarUsuarios {
  busqueda?: string;
  rol?: RolUsuario | "";
  estado?: "activo" | "inactivo" | "";
  pagina?: number;
  tamano_pagina?: number;
}

export interface CrearUsuarioPayload {
  username: string;
  nombres: string;
  apellidos: string;
  correo: string;
  password: string;
  telefono?: string | null;
  rol_codigo: RolUsuario;
}

export interface ActualizarUsuarioPayload {
  nombres: string;
  apellidos: string;
  correo: string;
  telefono?: string | null;
}

export const usuariosService = {
  async listarOperariosDisponibles(): Promise<Array<Pick<Usuario, "id" | "username" | "nombre_completo">>> {
    const { data } = await httpClient.get<Array<Pick<Usuario, "id" | "username" | "nombre_completo">>>("/operarios/disponibles/");
    return data;
  },
  async listar(
    params: ParametrosListarUsuarios,
  ): Promise<ListadoPaginado<Usuario>> {
    const query: Record<string, string | number> = {
      pagina: params.pagina ?? 1,
      tamano_pagina: params.tamano_pagina ?? 10,
    };
    if (params.busqueda?.trim()) {
      query.busqueda = params.busqueda.trim();
    }
    if (params.rol) {
      query.rol = params.rol;
    }
    if (params.estado) {
      query.estado = params.estado;
    }
    const { data } = await httpClient.get<ListadoPaginado<Usuario>>(
      "/usuarios/",
      { params: query },
    );
    return data;
  },

  async obtener(id: string): Promise<Usuario> {
    const { data } = await httpClient.get<Usuario>(`/usuarios/${id}/`);
    return data;
  },

  async crear(payload: CrearUsuarioPayload): Promise<Usuario> {
    const { data } = await httpClient.post<Usuario>("/usuarios/", payload);
    return data;
  },

  async actualizar(
    id: string,
    payload: ActualizarUsuarioPayload,
  ): Promise<Usuario> {
    const { data } = await httpClient.patch<Usuario>(
      `/usuarios/${id}/`,
      payload,
    );
    return data;
  },

  async desactivar(id: string): Promise<Usuario> {
    const { data } = await httpClient.post<Usuario>(
      `/usuarios/${id}/desactivar/`,
    );
    return data;
  },

  async activar(id: string): Promise<Usuario> {
    const { data } = await httpClient.post<Usuario>(`/usuarios/${id}/activar/`);
    return data;
  },

  async asignarRol(id: string, rol_codigo: RolUsuario): Promise<Usuario> {
    const { data } = await httpClient.patch<Usuario>(`/usuarios/${id}/rol/`, {
      rol_codigo,
    });
    return data;
  },

  async listarRoles(): Promise<RolInfo[]> {
    const { data } = await httpClient.get<RolInfo[]>("/roles/");
    return data;
  },
};
