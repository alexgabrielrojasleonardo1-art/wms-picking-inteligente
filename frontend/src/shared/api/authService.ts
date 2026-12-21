import { httpClient, refreshClient } from "@/shared/api/httpClient";
import type {
  LoginResponse,
  RefreshResponse,
  Usuario,
} from "@/shared/types/sistema";

export const authService = {
  async iniciarSesion(credenciales: {
    identificador: string;
    password: string;
  }): Promise<LoginResponse> {
    const { data } = await httpClient.post<LoginResponse>(
      "/auth/token/",
      credenciales,
    );
    return data;
  },

  async renovarSesion(): Promise<RefreshResponse> {
    const { data } = await refreshClient.post<RefreshResponse>(
      "/auth/token/refresh/",
      {},
    );
    return data;
  },

  async cerrarSesion(): Promise<void> {
    await refreshClient.post("/auth/logout/", {});
  },

  async obtenerPerfil(): Promise<Usuario> {
    const { data } = await httpClient.get<Usuario>("/auth/me/");
    return data;
  },
};
