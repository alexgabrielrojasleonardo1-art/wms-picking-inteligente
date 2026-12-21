import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { useUiStore } from "@/app/store/useUiStore";
import { ApiClientError } from "@/shared/api/httpClient";
import { usuariosService } from "@/shared/api/usuariosService";
import { Button } from "@/shared/components/ui/Button";
import {
  FormField,
  SelectInput,
  TextInput,
} from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import type { RolInfo, RolUsuario, Usuario } from "@/shared/types/sistema";

const esquemaCrearUsuario = z.object({
  username: z
    .string()
    .trim()
    .min(3, "Minimo 3 caracteres.")
    .max(50, "Maximo 50 caracteres.")
    .regex(/^[a-zA-Z0-9._-]+$/, "Solo letras, numeros, punto, guion o guion bajo."),
  nombres: z.string().trim().min(2, "Minimo 2 caracteres.").max(100),
  apellidos: z.string().trim().min(2, "Minimo 2 caracteres.").max(100),
  correo: z.string().trim().email("Correo electronico invalido."),
  telefono: z
    .string()
    .trim()
    .optional()
    .refine(
      (v) => !v || /^[0-9+\-\s()]{7,25}$/.test(v),
      "Telefono invalido (7 a 25 digitos o simbolos validos).",
    ),
  rol_codigo: z.enum(["ADMINISTRADOR", "SUPERVISOR", "OPERARIO"]),
  password: z.string().min(8, "Minimo 8 caracteres."),
});

type DatosCrearUsuario = z.infer<typeof esquemaCrearUsuario>;

const esquemaEditarUsuario = z.object({
  nombres: z.string().trim().min(2, "Minimo 2 caracteres.").max(100),
  apellidos: z.string().trim().min(2, "Minimo 2 caracteres.").max(100),
  correo: z.string().trim().email("Correo electronico invalido."),
  telefono: z
    .string()
    .trim()
    .optional()
    .refine(
      (v) => !v || /^[0-9+\-\s()]{7,25}$/.test(v),
      "Telefono invalido (7 a 25 digitos o simbolos validos).",
    ),
});

type DatosEditarUsuario = z.infer<typeof esquemaEditarUsuario>;

function MensajeErrorApi({ error }: { error: unknown }) {
  if (!error) {
    return null;
  }
  const mensaje =
    error instanceof ApiClientError
      ? error.message
      : "Ocurrio un error al procesar la solicitud.";
  const detalles =
    error instanceof ApiClientError && error.detalles?.errores
      ? (error.detalles.errores as string[])
      : [];

  return (
    <div
      role="alert"
      className="flex items-start gap-2 rounded border border-wms-estado-errorBorder bg-wms-estado-errorBg p-3 text-xs text-wms-estado-error"
    >
      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div>
        <p className="font-semibold">{mensaje}</p>
        {detalles.length > 0 ? (
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-wms-ink-700">
            {detalles.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
    </div>
  );
}

export function CrearUsuarioModal({
  abierto,
  roles,
  onCerrar,
}: {
  abierto: boolean;
  roles: RolInfo[];
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<DatosCrearUsuario>({
    resolver: zodResolver(esquemaCrearUsuario),
    defaultValues: {
      username: "",
      nombres: "",
      apellidos: "",
      correo: "",
      telefono: "",
      rol_codigo: "OPERARIO",
      password: "",
    },
  });

  useEffect(() => {
    if (abierto) {
      reset();
    }
  }, [abierto, reset]);

  const mutacion = useMutation({
    mutationFn: (valores: DatosCrearUsuario) =>
      usuariosService.crear({
        ...valores,
        telefono: valores.telefono || null,
      }),
    onSuccess: (creado) => {
      void queryClient.invalidateQueries({ queryKey: ["usuarios"] });
      notificarExito(`Usuario ${creado.username} registrado correctamente.`);
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={abierto}
      titulo="Registrar nuevo usuario"
      subtitulo="La contrasena se valida y almacena mediante el sistema criptografico de Django."
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        onSubmit={handleSubmit((v) => mutacion.mutate(v))}
        className="space-y-4"
        noValidate
      >
        {mutacion.isError ? <MensajeErrorApi error={mutacion.error} /> : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="crear-username"
            etiqueta="Usuario"
            obligatorio
            error={errors.username?.message}
          >
            <TextInput
              id="crear-username"
              placeholder="ej. jperez"
              conError={Boolean(errors.username)}
              {...register("username")}
            />
          </FormField>

          <FormField
            id="crear-rol"
            etiqueta="Rol"
            obligatorio
            error={errors.rol_codigo?.message}
          >
            <SelectInput
              id="crear-rol"
              conError={Boolean(errors.rol_codigo)}
              {...register("rol_codigo")}
            >
              {(roles.length > 0
                ? roles.map((r) => ({ codigo: r.codigo, nombre: r.nombre }))
                : [
                    { codigo: "OPERARIO", nombre: "Operario" },
                    { codigo: "SUPERVISOR", nombre: "Supervisor" },
                    { codigo: "ADMINISTRADOR", nombre: "Administrador" },
                  ]
              ).map((rol) => (
                <option key={rol.codigo} value={rol.codigo}>
                  {rol.nombre} ({rol.codigo})
                </option>
              ))}
            </SelectInput>
          </FormField>

          <FormField
            id="crear-nombres"
            etiqueta="Nombres"
            obligatorio
            error={errors.nombres?.message}
          >
            <TextInput
              id="crear-nombres"
              conError={Boolean(errors.nombres)}
              {...register("nombres")}
            />
          </FormField>

          <FormField
            id="crear-apellidos"
            etiqueta="Apellidos"
            obligatorio
            error={errors.apellidos?.message}
          >
            <TextInput
              id="crear-apellidos"
              conError={Boolean(errors.apellidos)}
              {...register("apellidos")}
            />
          </FormField>

          <FormField
            id="crear-correo"
            etiqueta="Correo electronico"
            obligatorio
            error={errors.correo?.message}
          >
            <TextInput
              id="crear-correo"
              type="email"
              conError={Boolean(errors.correo)}
              {...register("correo")}
            />
          </FormField>

          <FormField
            id="crear-telefono"
            etiqueta="Telefono"
            error={errors.telefono?.message}
          >
            <TextInput
              id="crear-telefono"
              placeholder="Opcional"
              conError={Boolean(errors.telefono)}
              {...register("telefono")}
            />
          </FormField>
        </div>

        <FormField
          id="crear-password"
          etiqueta="Contrasena inicial"
          obligatorio
          ayuda="Minimo 8 caracteres; evita contrasenas comunes o solo numericas."
          error={errors.password?.message}
        >
          <TextInput
            id="crear-password"
            type="password"
            conError={Boolean(errors.password)}
            {...register("password")}
          />
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" onClick={onCerrar} type="button">
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            Crear usuario
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function EditarUsuarioModal({
  usuario,
  onCerrar,
}: {
  usuario: Usuario | null;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<DatosEditarUsuario>({
    resolver: zodResolver(esquemaEditarUsuario),
    defaultValues: {
      nombres: usuario?.nombres ?? "",
      apellidos: usuario?.apellidos ?? "",
      correo: usuario?.correo ?? "",
      telefono: usuario?.telefono ?? "",
    },
  });

  useEffect(() => {
    if (usuario) {
      reset({
        nombres: usuario.nombres,
        apellidos: usuario.apellidos,
        correo: usuario.correo,
        telefono: usuario.telefono ?? "",
      });
    }
  }, [usuario, reset]);

  const mutacion = useMutation({
    mutationFn: (valores: DatosEditarUsuario) =>
      usuariosService.actualizar(usuario!.id, {
        ...valores,
        telefono: valores.telefono || null,
      }),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["usuarios"] });
      notificarExito(`Usuario ${actualizado.username} actualizado correctamente.`);
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={Boolean(usuario)}
      titulo="Editar datos de usuario"
      subtitulo={usuario ? `@${usuario.username}` : undefined}
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        onSubmit={handleSubmit((v) => mutacion.mutate(v))}
        className="space-y-4"
        noValidate
      >
        {mutacion.isError ? <MensajeErrorApi error={mutacion.error} /> : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="editar-nombres"
            etiqueta="Nombres"
            obligatorio
            error={errors.nombres?.message}
          >
            <TextInput
              id="editar-nombres"
              conError={Boolean(errors.nombres)}
              {...register("nombres")}
            />
          </FormField>

          <FormField
            id="editar-apellidos"
            etiqueta="Apellidos"
            obligatorio
            error={errors.apellidos?.message}
          >
            <TextInput
              id="editar-apellidos"
              conError={Boolean(errors.apellidos)}
              {...register("apellidos")}
            />
          </FormField>

          <FormField
            id="editar-correo"
            etiqueta="Correo electronico"
            obligatorio
            error={errors.correo?.message}
          >
            <TextInput
              id="editar-correo"
              type="email"
              conError={Boolean(errors.correo)}
              {...register("correo")}
            />
          </FormField>

          <FormField
            id="editar-telefono"
            etiqueta="Telefono"
            error={errors.telefono?.message}
          >
            <TextInput
              id="editar-telefono"
              conError={Boolean(errors.telefono)}
              {...register("telefono")}
            />
          </FormField>
        </div>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" onClick={onCerrar} type="button">
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            Guardar cambios
          </Button>
        </div>
      </form>
    </Modal>
  );
}

const esquemaRol = z.object({
  rol_codigo: z.enum(["ADMINISTRADOR", "SUPERVISOR", "OPERARIO"]),
});

export function AsignarRolModal({
  usuario,
  roles,
  onCerrar,
}: {
  usuario: Usuario | null;
  roles: RolInfo[];
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const { register, handleSubmit, reset } = useForm<{ rol_codigo: RolUsuario }>({
    resolver: zodResolver(esquemaRol),
    defaultValues: { rol_codigo: usuario?.rol.codigo ?? "OPERARIO" },
  });

  useEffect(() => {
    if (usuario) {
      reset({ rol_codigo: usuario.rol.codigo });
    }
  }, [usuario, reset]);

  const mutacion = useMutation({
    mutationFn: (valores: { rol_codigo: RolUsuario }) =>
      usuariosService.asignarRol(usuario!.id, valores.rol_codigo),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["usuarios"] });
      notificarExito(
        `Rol ${actualizado.rol.codigo} asignado a ${actualizado.username}.`,
      );
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={Boolean(usuario)}
      titulo="Asignar rol de usuario"
      subtitulo={
        usuario ? `${usuario.nombre_completo} (${usuario.username})` : undefined
      }
      anchoMaximo="md"
      onCerrar={() => {
        mutacion.reset();
        onCerrar();
      }}
    >
      <form
        onSubmit={handleSubmit((v) => mutacion.mutate(v))}
        className="space-y-4"
      >
        {mutacion.isError ? <MensajeErrorApi error={mutacion.error} /> : null}

        <FormField
          id="asignar-rol-select"
          etiqueta="Nuevo rol"
          obligatorio
          ayuda="El cambio queda registrado en la bitacora de auditoria."
        >
          <SelectInput id="asignar-rol-select" {...register("rol_codigo")}>
            {(roles.length > 0
              ? roles.map((r) => ({ codigo: r.codigo, nombre: r.nombre }))
              : [
                  { codigo: "OPERARIO", nombre: "Operario" },
                  { codigo: "SUPERVISOR", nombre: "Supervisor" },
                  { codigo: "ADMINISTRADOR", nombre: "Administrador" },
                ]
            ).map((rol) => (
              <option key={rol.codigo} value={rol.codigo}>
                {rol.nombre} ({rol.codigo})
              </option>
            ))}
          </SelectInput>
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" onClick={onCerrar} type="button">
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            Confirmar rol
          </Button>
        </div>
      </form>
    </Modal>
  );
}
