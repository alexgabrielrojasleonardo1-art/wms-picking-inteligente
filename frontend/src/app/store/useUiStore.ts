import { create } from "zustand";

export interface NotificacionUi {
  id: number;
  tipo: "exito" | "error";
  mensaje: string;
}

interface UiState {
  sidebarColapsado: boolean;
  menuMovilAbierto: boolean;
  notificacion: NotificacionUi | null;
  alternarSidebar: () => void;
  establecerMenuMovil: (abierto: boolean) => void;
  notificarExito: (mensaje: string) => void;
  notificarError: (mensaje: string) => void;
  limpiarNotificacion: () => void;
}

let temporizadorNotificacion: ReturnType<typeof setTimeout> | null = null;

function programarLimpieza(set: (partial: Partial<UiState>) => void, id: number) {
  if (temporizadorNotificacion) {
    clearTimeout(temporizadorNotificacion);
  }
  temporizadorNotificacion = setTimeout(() => {
    set({ notificacion: null });
    void id;
  }, 4500);
}

export const useUiStore = create<UiState>((set) => ({
  sidebarColapsado: false,
  menuMovilAbierto: false,
  notificacion: null,
  alternarSidebar: () =>
    set((state) => ({ sidebarColapsado: !state.sidebarColapsado })),
  establecerMenuMovil: (abierto) => set({ menuMovilAbierto: abierto }),
  notificarExito: (mensaje) => {
    const id = Date.now();
    set({ notificacion: { id, tipo: "exito", mensaje } });
    programarLimpieza(set, id);
  },
  notificarError: (mensaje) => {
    const id = Date.now();
    set({ notificacion: { id, tipo: "error", mensaje } });
    programarLimpieza(set, id);
  },
  limpiarNotificacion: () => {
    if (temporizadorNotificacion) {
      clearTimeout(temporizadorNotificacion);
      temporizadorNotificacion = null;
    }
    set({ notificacion: null });
  },
}));
