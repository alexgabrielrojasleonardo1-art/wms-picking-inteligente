import { create } from "zustand";

import type { RolUsuario, Usuario } from "@/shared/types/sistema";

interface AuthState {
  accessToken: string | null;
  usuario: Usuario | null;
  username: string | null;
  rolVisual: RolUsuario | null;
  autenticado: boolean;
  inicializando: boolean;
  establecerSesion: (params: { accessToken: string; usuario: Usuario }) => void;
  actualizarAccessToken: (accessToken: string) => void;
  establecerUsuario: (usuario: Usuario) => void;
  marcarInicializado: () => void;
  cerrarSesion: () => void;
}

/**
 * Almacena el access token exclusivamente en memoria (nunca en localStorage ni sessionStorage).
 * La persistencia entre recargas ocurre via cookie HttpOnly gestionada por el backend.
 */
export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  usuario: null,
  username: null,
  rolVisual: null,
  autenticado: false,
  inicializando: true,
  establecerSesion: ({ accessToken, usuario }) =>
    set({
      accessToken,
      usuario,
      username: usuario.username,
      rolVisual: usuario.rol.codigo,
      autenticado: true,
      inicializando: false,
    }),
  actualizarAccessToken: (accessToken) => set({ accessToken }),
  establecerUsuario: (usuario) =>
    set({
      usuario,
      username: usuario.username,
      rolVisual: usuario.rol.codigo,
      autenticado: true,
      inicializando: false,
    }),
  marcarInicializado: () => set({ inicializando: false }),
  cerrarSesion: () =>
    set({
      accessToken: null,
      usuario: null,
      username: null,
      rolVisual: null,
      autenticado: false,
      inicializando: false,
    }),
}));
