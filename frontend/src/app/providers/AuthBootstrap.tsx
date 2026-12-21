import { useEffect, type ReactNode } from "react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { authService } from "@/shared/api/authService";
import { solicitarRenovacionToken } from "@/shared/api/httpClient";

/**
 * Restaura la sesion al recargar el navegador usando la cookie HttpOnly de refresh
 * sin leer ni persistir tokens en localStorage.
 */
export function AuthBootstrap({ children }: { children: ReactNode }) {
  const establecerSesion = useAuthStore((state) => state.establecerSesion);
  const cerrarSesion = useAuthStore((state) => state.cerrarSesion);

  useEffect(() => {
    let cancelado = false;

    async function hidratarSesion() {
      try {
        const nuevoAccess = await solicitarRenovacionToken();
        if (cancelado) {
          return;
        }
        const perfil = await authService.obtenerPerfil();
        if (cancelado) {
          return;
        }
        establecerSesion({ accessToken: nuevoAccess, usuario: perfil });
      } catch {
        if (!cancelado) {
          cerrarSesion();
        }
      }
    }

    void hidratarSesion();
    return () => {
      cancelado = true;
    };
  }, [establecerSesion, cerrarSesion]);

  return <>{children}</>;
}
