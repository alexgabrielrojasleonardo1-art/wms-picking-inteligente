import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, ShieldCheck, UserCircle2 } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { useAuthStore } from "@/app/store/useAuthStore";
import { authService } from "@/shared/api/authService";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { Panel } from "@/shared/components/ui/Panel";
import { ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";

function formatearFecha(iso: string | null): string {
  if (!iso) {
    return "Sin registro";
  }
  return new Date(iso).toLocaleString("es-CO");
}

export function PerfilPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { cerrarSesion, establecerUsuario } = useAuthStore();

  const consultaPerfil = useQuery({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      const perfil = await authService.obtenerPerfil();
      establecerUsuario(perfil);
      return perfil;
    },
  });

  const mutacionLogout = useMutation({
    mutationFn: () => authService.cerrarSesion(),
    onSettled: () => {
      cerrarSesion();
      queryClient.clear();
      navigate("/acceso", { replace: true });
    },
  });

  if (consultaPerfil.isLoading) {
    return (
      <Panel>
        <LoadingState mensaje="Consultando informacion de tu cuenta..." />
      </Panel>
    );
  }

  if (consultaPerfil.isError || !consultaPerfil.data) {
    return (
      <ErrorState
        titulo="No fue posible cargar tu perfil"
        mensaje={
          consultaPerfil.error instanceof Error
            ? consultaPerfil.error.message
            : "Intenta recargar la pagina."
        }
        onReintentar={() => void consultaPerfil.refetch()}
      />
    );
  }

  const perfil = consultaPerfil.data;

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <UserCircle2 className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Mi perfil
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Informacion de cuenta y permisos efectivos asociados a tu rol.
            </p>
          </div>
        </div>

        <Button
          variant="secondary"
          size="sm"
          cargando={mutacionLogout.isPending}
          onClick={() => mutacionLogout.mutate()}
          iconoIzquierda={<LogOut className="h-3.5 w-3.5" />}
        >
          Cerrar sesion
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Panel
          titulo="Datos de la cuenta"
          subtitulo="Solo lectura — los cambios de rol y estado son gestionados por un Administrador"
          className="lg:col-span-7"
          acciones={
            <Badge variante={perfil.activo ? "operativo" : "incidencia"} punto>
              {perfil.activo ? "Activo" : "Inactivo"}
            </Badge>
          }
        >
          <dl className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Nombre completo
              </dt>
              <dd className="mt-1 font-medium text-wms-ink-900">
                {perfil.nombre_completo}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Nombre de usuario
              </dt>
              <dd className="mt-1 font-mono text-xs text-wms-ink-900">
                {perfil.username}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Correo electronico
              </dt>
              <dd className="mt-1 text-wms-ink-900">{perfil.correo}</dd>
            </div>
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Telefono
              </dt>
              <dd className="mt-1 text-wms-ink-900">
                {perfil.telefono || "No registrado"}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Rol asignado
              </dt>
              <dd className="mt-1">
                <Badge variante="acento">{perfil.rol.codigo}</Badge>
              </dd>
            </div>
            <div>
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Ultimo acceso
              </dt>
              <dd className="mt-1 font-mono text-xs text-wms-ink-700 tabular-nums">
                {formatearFecha(perfil.ultimo_acceso)}
              </dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Fecha de creacion
              </dt>
              <dd className="mt-1 font-mono text-xs text-wms-ink-700 tabular-nums">
                {formatearFecha(perfil.creado_en)}
              </dd>
            </div>
          </dl>
        </Panel>

        <Panel
          titulo="Alcance del rol"
          subtitulo={perfil.rol.nombre}
          className="lg:col-span-5"
        >
          <div className="space-y-4">
            <div className="flex items-start gap-2.5 rounded border border-wms-border bg-wms-canvas p-3 text-xs text-wms-ink-700">
              <ShieldCheck
                className="mt-0.5 h-4 w-4 shrink-0 text-wms-navy-700"
                aria-hidden="true"
              />
              <p className="leading-5">{perfil.rol.descripcion}</p>
            </div>

            <div>
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-500">
                Permisos efectivos ({perfil.rol.permisos.length})
              </p>
              <ul className="flex flex-wrap gap-1.5">
                {perfil.rol.permisos.map((permiso) => (
                  <li
                    key={permiso}
                    className="rounded border border-wms-border bg-wms-subtle px-2 py-0.5 font-mono text-[11px] text-wms-navy-900"
                  >
                    {permiso}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  );
}
