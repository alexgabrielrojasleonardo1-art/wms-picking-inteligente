import type { ReactNode } from "react";
import { ShieldAlert } from "lucide-react";
import { Link, Navigate, useLocation } from "react-router-dom";

import { obtenerRutaInicialPorRol } from "@/app/router/navigation";
import { useAuthStore } from "@/app/store/useAuthStore";
import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, LoadingState } from "@/shared/components/ui/StateDisplay";
import type { RolUsuario } from "@/shared/types/sistema";

interface ProtectedRouteProps {
  children: ReactNode;
  rolesPermitidos?: RolUsuario[];
}

export function AccesoDenegadoPanel() {
  const rol = useAuthStore((state) => state.rolVisual);
  const rutaInicio = obtenerRutaInicialPorRol(rol);

  return (
    <Panel>
      <EmptyState
        titulo="Acceso denegado (403)"
        descripcion="Tu perfil de usuario no tiene autorizacion para consultar o administrar este modulo. Las restricciones tambien se validan en el servidor backend."
        icono={
          <ShieldAlert
            className="h-5 w-5 text-wms-estado-error"
            aria-hidden="true"
          />
        }
        accion={
          <Link
            to={rutaInicio}
            className="inline-flex h-8 items-center rounded border border-wms-navy-900 bg-wms-navy-900 px-3 text-xs font-medium text-white hover:bg-wms-navy-700"
          >
            Volver a mi vista principal
          </Link>
        }
      />
    </Panel>
  );
}

export function ProtectedRoute({
  children,
  rolesPermitidos,
}: ProtectedRouteProps) {
  const { autenticado, inicializando, rolVisual } = useAuthStore();
  const location = useLocation();

  if (inicializando) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-wms-canvas">
        <Panel>
          <LoadingState mensaje="Verificando sesion segura..." />
        </Panel>
      </div>
    );
  }

  if (!autenticado) {
    return <Navigate to="/acceso" state={{ from: location }} replace />;
  }

  if (
    rolesPermitidos &&
    rolesPermitidos.length > 0 &&
    (!rolVisual || !rolesPermitidos.includes(rolVisual))
  ) {
    return <AccesoDenegadoPanel />;
  }

  return <>{children}</>;
}
