import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { z } from "zod";

import { obtenerRutaInicialPorRol } from "@/app/router/navigation";
import { useAuthStore } from "@/app/store/useAuthStore";
import { authService } from "@/shared/api/authService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Button } from "@/shared/components/ui/Button";
import { FormField, TextInput } from "@/shared/components/ui/FormControls";

const esquemaLogin = z.object({
  identificador: z
    .string()
    .trim()
    .min(3, "Ingresa tu nombre de usuario o correo electronico."),
  password: z
    .string()
    .min(1, "Ingresa tu contrasena."),
});

type DatosLogin = z.infer<typeof esquemaLogin>;

interface LocationState {
  from?: { pathname?: string };
}

export function AccesoPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const [mostrarPassword, setMostrarPassword] = useState(false);

  const { autenticado, rolVisual, inicializando, establecerSesion } =
    useAuthStore();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<DatosLogin>({
    resolver: zodResolver(esquemaLogin),
    defaultValues: { identificador: "", password: "" },
  });

  const mutacionLogin = useMutation({
    mutationFn: (valores: DatosLogin) => authService.iniciarSesion(valores),
    onSuccess: (respuesta) => {
      queryClient.clear();
      establecerSesion({
        accessToken: respuesta.access,
        usuario: respuesta.usuario,
      });
      const destinoPrevio = (location.state as LocationState | null)?.from
        ?.pathname;
      const rutaDefecto = obtenerRutaInicialPorRol(respuesta.usuario.rol.codigo);
      const destinoFinal =
        destinoPrevio && destinoPrevio !== "/acceso"
          ? destinoPrevio
          : rutaDefecto;
      navigate(destinoFinal, { replace: true });
    },
  });

  if (!inicializando && autenticado) {
    return <Navigate to={obtenerRutaInicialPorRol(rolVisual)} replace />;
  }

  return (
    <div className="flex min-h-screen flex-col bg-wms-canvas lg:flex-row">
      <aside className="flex flex-col justify-between bg-wms-navy-900 px-8 py-10 text-slate-100 lg:w-[44%] lg:max-w-lg lg:px-10 lg:py-12">
        <div>
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded border border-wms-navy-600 bg-wms-navy-950">
              <svg
                width="22"
                height="22"
                viewBox="0 0 32 32"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M6 9.5L16 4.5L26 9.5V22.5L16 27.5L6 22.5V9.5Z"
                  stroke="#E99A35"
                  strokeWidth="2.4"
                  strokeLinejoin="round"
                />
                <path
                  d="M6 9.5L16 14.5L26 9.5M16 14.5V27.5"
                  stroke="#FFFFFF"
                  strokeWidth="2"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <div>
              <p className="text-base font-semibold tracking-tight text-white">
                Picking Inteligente
              </p>
              <p className="font-mono text-[11px] uppercase tracking-wider text-slate-300">
                Sistema Empresarial WMS
              </p>
            </div>
          </div>

          <div className="mt-12 space-y-4">
            <p className="font-mono text-[11px] uppercase tracking-widest text-wms-amber-500">
              Control de Acceso Operativo
            </p>
            <h1 className="text-2xl font-semibold leading-snug tracking-tight text-white">
              Plataforma de gestion de almacenes, inventario y rutas de picking.
            </h1>
            <p className="text-sm leading-6 text-slate-300">
              Ingresa con las credenciales asignadas por el administrador del
              sistema. El acceso a cada modulo se valida en el servidor segun tu
              rol operativo.
            </p>
          </div>
        </div>

        <div className="mt-10 border-t border-wms-navy-700 pt-5">
          <div className="flex items-start gap-2.5 text-xs text-slate-300">
            <ShieldCheck
              className="mt-0.5 h-4 w-4 shrink-0 text-wms-amber-500"
              aria-hidden="true"
            />
            <div className="space-y-1">
              <p className="font-medium text-white">
                Acceso seguro y auditado
              </p>
              <p className="text-[11px] leading-5 text-slate-400">
                Las sesiones y operaciones administrativas quedan registradas y
                protegidas segun tu perfil operativo.
              </p>
            </div>
          </div>
        </div>
      </aside>

      <main className="flex flex-1 items-center justify-center px-6 py-10 lg:px-12">
        <div className="w-full max-w-md rounded-md border border-wms-border bg-wms-surface p-7">
          <div className="border-b border-wms-border pb-4">
            <div className="flex items-center gap-2 text-wms-navy-900">
              <Lock className="h-4 w-4 text-wms-amber-500" aria-hidden="true" />
              <h2 className="text-base font-semibold">Iniciar sesion</h2>
            </div>
            <p className="mt-1 text-xs text-wms-ink-500">
              Introduce tu usuario o correo corporativo y tu contrasena.
            </p>
          </div>

          <form
            onSubmit={handleSubmit((valores) => mutacionLogin.mutate(valores))}
            className="mt-5 space-y-4"
            noValidate
          >
            {mutacionLogin.isError ? (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded border border-wms-estado-errorBorder bg-wms-estado-errorBg p-3 text-xs text-wms-estado-error"
              >
                <ShieldAlert
                  className="mt-0.5 h-4 w-4 shrink-0"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-semibold">No fue posible iniciar sesion</p>
                  <p className="mt-0.5 text-wms-ink-700">
                    {mutacionLogin.error instanceof ApiClientError
                      ? mutacionLogin.error.message
                      : "Verifica tus credenciales o la disponibilidad del servidor."}
                  </p>
                </div>
              </div>
            ) : null}

            <FormField
              id="identificador"
              etiqueta="Usuario o correo"
              obligatorio
              error={errors.identificador?.message}
            >
              <TextInput
                id="identificador"
                autoComplete="username"
                placeholder="usuario o correo@empresa.com"
                conError={Boolean(errors.identificador)}
                {...register("identificador")}
              />
            </FormField>

            <FormField
              id="password"
              etiqueta="Contrasena"
              obligatorio
              error={errors.password?.message}
            >
              <div className="relative">
                <TextInput
                  id="password"
                  type={mostrarPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="Ingresa tu contrasena"
                  conError={Boolean(errors.password)}
                  className="pr-10"
                  {...register("password")}
                />
                <button
                  type="button"
                  onClick={() => setMostrarPassword((prev) => !prev)}
                  aria-label={
                    mostrarPassword
                      ? "Ocultar contrasena"
                      : "Mostrar contrasena"
                  }
                  className="absolute inset-y-0 right-0 flex w-9 items-center justify-center text-wms-ink-500 hover:text-wms-navy-900"
                >
                  {mostrarPassword ? (
                    <EyeOff className="h-4 w-4" aria-hidden="true" />
                  ) : (
                    <Eye className="h-4 w-4" aria-hidden="true" />
                  )}
                </button>
              </div>
            </FormField>

            <Button
              type="submit"
              variant="primary"
              cargando={mutacionLogin.isPending}
              className="mt-2 w-full"
              iconoIzquierda={<KeyRound className="h-4 w-4" />}
            >
              Iniciar sesion
            </Button>
          </form>

          <p className="mt-5 border-t border-wms-border pt-4 text-[11px] leading-5 text-wms-ink-500">
            El aprovisionamiento de cuentas es gestionado exclusivamente por un
            usuario Administrador.
          </p>
        </div>
      </main>
    </div>
  );
}
