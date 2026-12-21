import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { almacenesService } from "@/shared/api/almacenesService";
import { useUiStore } from "@/app/store/useUiStore";
import { ApiClientError } from "@/shared/api/httpClient";
import { Button } from "@/shared/components/ui/Button";
import {
  FormField,
  SelectInput,
  TextInput,
} from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import type { Almacen, Pasillo, Ubicacion } from "@/shared/types/almacenes";

function ErrorAlerta({ error }: { error: unknown }) {
  if (!error) return null;
  const mensaje =
    error instanceof ApiClientError
      ? error.message
      : "No fue posible procesar la solicitud.";
  return (
    <div
      role="alert"
      className="flex items-start gap-2 rounded border border-wms-estado-errorBorder bg-wms-estado-errorBg p-3 text-xs text-wms-estado-error"
    >
      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <p className="font-medium">{mensaje}</p>
    </div>
  );
}

const esquemaAlmacen = z.object({
  nombre: z.string().trim().min(2, "Minimo 2 caracteres.").max(120),
  codigo: z
    .string()
    .trim()
    .min(2, "Minimo 2 caracteres.")
    .max(30)
    .regex(/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/, "Solo alfanumericos, guion o guion bajo."),
  descripcion: z.string().max(500).optional(),
  direccion: z.string().max(255).optional(),
  responsable: z.string().max(120).optional(),
  observaciones: z.string().max(500).optional(),
  num_pasillos: z.coerce
    .number()
    .int("Debe ser entero.")
    .min(1, "Debe ser mayor que cero.")
    .max(1000),
  num_niveles: z.coerce
    .number()
    .int("Debe ser entero.")
    .min(1, "Debe ser mayor que cero.")
    .max(99),
  activo: z.boolean().default(true),
});

type DatosAlmacen = z.infer<typeof esquemaAlmacen>;

export function AlmacenFormModal({
  abierto,
  almacenEditando,
  onCerrar,
}: {
  abierto: boolean;
  almacenEditando: Almacen | null;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<DatosAlmacen>({
    resolver: zodResolver(esquemaAlmacen),
    defaultValues: {
      nombre: "",
      codigo: "",
      descripcion: "",
      direccion: "",
      responsable: "",
      observaciones: "",
      num_pasillos: 4,
      num_niveles: 3,
      activo: true,
    },
  });

  useEffect(() => {
    if (!abierto) return;
    if (almacenEditando) {
      reset({
        nombre: almacenEditando.nombre,
        codigo: almacenEditando.codigo,
        descripcion: almacenEditando.descripcion,
        direccion: almacenEditando.direccion,
        responsable: almacenEditando.responsable,
        observaciones: almacenEditando.observaciones,
        num_pasillos: almacenEditando.num_pasillos,
        num_niveles: almacenEditando.num_niveles,
        activo: almacenEditando.activo,
      });
    } else {
      reset({
        nombre: "",
        codigo: "",
        descripcion: "",
        direccion: "",
        responsable: "",
        observaciones: "",
        num_pasillos: 4,
        num_niveles: 3,
        activo: true,
      });
    }
  }, [abierto, almacenEditando, reset]);

  const mutacion = useMutation({
    mutationFn: (valores: DatosAlmacen) => {
      if (almacenEditando) {
        return almacenesService.actualizar(almacenEditando.id, {
          nombre: valores.nombre,
          codigo: valores.codigo,
          descripcion: valores.descripcion ?? "",
          direccion: valores.direccion ?? "",
          responsable: valores.responsable ?? "",
          observaciones: valores.observaciones ?? "",
          num_pasillos: valores.num_pasillos,
          num_niveles: valores.num_niveles,
        });
      }
      return almacenesService.crear({
        ...valores,
        descripcion: valores.descripcion ?? "",
        direccion: valores.direccion ?? "",
        responsable: valores.responsable ?? "",
        observaciones: valores.observaciones ?? "",
      });
    },
    onSuccess: (guardado) => {
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      if (almacenEditando) {
        void queryClient.invalidateQueries({
          queryKey: ["almacen", almacenEditando.id],
        });
      }
      notificarExito(
        almacenEditando
          ? `Almacen ${guardado.codigo} actualizado correctamente.`
          : `Almacen ${guardado.codigo} registrado correctamente.`,
      );
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={abierto}
      titulo={almacenEditando ? "Editar almacen" : "Registrar nuevo almacen"}
      subtitulo="Define la capacidad estructural (pasillos y niveles) de la sede fisica."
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
        {mutacion.isError ? <ErrorAlerta error={mutacion.error} /> : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            id="alm-codigo"
            etiqueta="Codigo"
            obligatorio
            ayuda="Ej. ALM01 (unico en el sistema)"
            error={errors.codigo?.message}
          >
            <TextInput
              id="alm-codigo"
              placeholder="ALM01"
              className="font-mono uppercase"
              conError={Boolean(errors.codigo)}
              {...register("codigo")}
            />
          </FormField>

          <FormField
            id="alm-nombre"
            etiqueta="Nombre del almacen"
            obligatorio
            error={errors.nombre?.message}
          >
            <TextInput
              id="alm-nombre"
              placeholder="Almacen Central Norte"
              conError={Boolean(errors.nombre)}
              {...register("nombre")}
            />
          </FormField>

          <FormField
            id="alm-pasillos"
            etiqueta="Numero de pasillos"
            obligatorio
            error={errors.num_pasillos?.message}
          >
            <TextInput
              id="alm-pasillos"
              type="number"
              min={1}
              conError={Boolean(errors.num_pasillos)}
              {...register("num_pasillos")}
            />
          </FormField>

          <FormField
            id="alm-niveles"
            etiqueta="Numero de niveles"
            obligatorio
            error={errors.num_niveles?.message}
          >
            <TextInput
              id="alm-niveles"
              type="number"
              min={1}
              max={99}
              conError={Boolean(errors.num_niveles)}
              {...register("num_niveles")}
            />
          </FormField>

          <FormField
            id="alm-direccion"
            etiqueta="Direccion"
            error={errors.direccion?.message}
          >
            <TextInput
              id="alm-direccion"
              placeholder="Zona Industrial / Calle..."
              conError={Boolean(errors.direccion)}
              {...register("direccion")}
            />
          </FormField>

          <FormField
            id="alm-responsable"
            etiqueta="Responsable"
            error={errors.responsable?.message}
          >
            <TextInput
              id="alm-responsable"
              placeholder="Nombre o cargo"
              conError={Boolean(errors.responsable)}
              {...register("responsable")}
            />
          </FormField>
        </div>

        <FormField
          id="alm-descripcion"
          etiqueta="Descripcion"
          error={errors.descripcion?.message}
        >
          <TextInput
            id="alm-descripcion"
            placeholder="Uso operativo del almacen"
            conError={Boolean(errors.descripcion)}
            {...register("descripcion")}
          />
        </FormField>

        <FormField
          id="alm-observaciones"
          etiqueta="Observaciones"
          error={errors.observaciones?.message}
        >
          <TextInput
            id="alm-observaciones"
            placeholder="Notas de infraestructura o seguridad"
            conError={Boolean(errors.observaciones)}
            {...register("observaciones")}
          />
        </FormField>

        {!almacenEditando ? (
          <label className="flex items-center gap-2 text-xs text-wms-ink-700">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-wms-borderStrong"
              {...register("activo")}
            />
            <span>Registrar almacen como activo</span>
          </label>
        ) : null}

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" type="button" onClick={onCerrar}>
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            {almacenEditando ? "Guardar cambios" : "Registrar almacen"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

const esquemaPasillo = z.object({
  codigo: z
    .string()
    .trim()
    .min(1, "Codigo obligatorio.")
    .max(20)
    .regex(/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/, "Solo alfanumericos, guion o guion bajo."),
  nombre: z.string().max(120).optional(),
  orden_secuencia: z.coerce
    .number()
    .int("Debe ser entero.")
    .min(1, "Minimo 1.")
    .max(9999),
});

type DatosPasillo = z.infer<typeof esquemaPasillo>;

export function PasilloFormModal({
  abierto,
  almacenId,
  pasilloEditando,
  siguienteOrden = 1,
  onCerrar,
}: {
  abierto: boolean;
  almacenId: string;
  pasilloEditando: Pasillo | null;
  siguienteOrden?: number;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<DatosPasillo>({
    resolver: zodResolver(esquemaPasillo),
    defaultValues: { codigo: "", nombre: "", orden_secuencia: siguienteOrden },
  });

  useEffect(() => {
    if (!abierto) return;
    if (pasilloEditando) {
      reset({
        codigo: pasilloEditando.codigo,
        nombre: pasilloEditando.nombre,
        orden_secuencia: pasilloEditando.orden_secuencia,
      });
    } else {
      reset({
        codigo: "",
        nombre: "",
        orden_secuencia: siguienteOrden,
      });
    }
  }, [abierto, pasilloEditando, siguienteOrden, reset]);

  const mutacion = useMutation({
    mutationFn: (valores: DatosPasillo) =>
      pasilloEditando
        ? almacenesService.actualizarPasillo(pasilloEditando.id, {
            codigo: valores.codigo,
            nombre: valores.nombre ?? "",
            orden_secuencia: valores.orden_secuencia,
          })
        : almacenesService.crearPasillo(almacenId, {
            codigo: valores.codigo,
            nombre: valores.nombre ?? "",
            orden_secuencia: valores.orden_secuencia,
          }),
    onSuccess: (guardado) => {
      void queryClient.invalidateQueries({ queryKey: ["pasillos", almacenId] });
      void queryClient.invalidateQueries({ queryKey: ["almacen", almacenId] });
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      notificarExito(
        pasilloEditando
          ? `Pasillo ${guardado.codigo} actualizado correctamente.`
          : `Pasillo ${guardado.codigo} registrado correctamente.`,
      );
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={abierto}
      titulo={pasilloEditando ? "Editar pasillo" : "Registrar pasillo"}
      subtitulo="El orden de secuencia se utiliza para futuros algoritmos de recorrido."
      anchoMaximo="md"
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
        {mutacion.isError ? <ErrorAlerta error={mutacion.error} /> : null}

        <FormField
          id="pas-codigo"
          etiqueta="Codigo de pasillo"
          obligatorio
          ayuda="Ej. P01 (unico dentro del almacen)"
          error={errors.codigo?.message}
        >
          <TextInput
            id="pas-codigo"
            placeholder="P01"
            className="font-mono uppercase"
            conError={Boolean(errors.codigo)}
            {...register("codigo")}
          />
        </FormField>

        <FormField
          id="pas-nombre"
          etiqueta="Nombre o descripcion"
          error={errors.nombre?.message}
        >
          <TextInput
            id="pas-nombre"
            placeholder="Ej. Pasillo Alta Rotacion"
            conError={Boolean(errors.nombre)}
            {...register("nombre")}
          />
        </FormField>

        <FormField
          id="pas-orden"
          etiqueta="Orden de secuencia"
          obligatorio
          error={errors.orden_secuencia?.message}
        >
          <TextInput
            id="pas-orden"
            type="number"
            min={1}
            conError={Boolean(errors.orden_secuencia)}
            {...register("orden_secuencia")}
          />
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" type="button" onClick={onCerrar}>
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            {pasilloEditando ? "Guardar cambios" : "Registrar pasillo"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

const esquemaUbicacion = z.object({
  pasillo_id: z.string().min(1, "Selecciona un pasillo."),
  estante: z
    .string()
    .trim()
    .min(1, "Estante obligatorio.")
    .max(20)
    .regex(/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/, "Solo alfanumericos, guion o guion bajo."),
  nivel: z.coerce
    .number()
    .int("Debe ser entero.")
    .min(1, "Minimo nivel 1.")
    .max(99),
  codigo_ubicacion: z.string().trim().max(80).optional(),
});

type DatosUbicacion = z.infer<typeof esquemaUbicacion>;

export function UbicacionFormModal({
  abierto,
  almacen,
  pasillos,
  ubicacionEditando,
  onCerrar,
}: {
  abierto: boolean;
  almacen: Almacen;
  pasillos: Pasillo[];
  ubicacionEditando: Ubicacion | null;
  onCerrar: () => void;
}) {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<DatosUbicacion>({
    resolver: zodResolver(esquemaUbicacion),
    defaultValues: {
      pasillo_id: pasillos[0]?.id ?? "",
      estante: "E01",
      nivel: 1,
      codigo_ubicacion: "",
    },
  });

  useEffect(() => {
    if (!abierto) return;
    if (ubicacionEditando) {
      reset({
        pasillo_id: ubicacionEditando.pasillo_id,
        estante: ubicacionEditando.estante,
        nivel: ubicacionEditando.nivel,
        codigo_ubicacion: ubicacionEditando.codigo_ubicacion,
      });
    } else {
      reset({
        pasillo_id: pasillos[0]?.id ?? "",
        estante: "E01",
        nivel: 1,
        codigo_ubicacion: "",
      });
    }
  }, [abierto, ubicacionEditando, pasillos, reset]);

  const pasilloIdActual = watch("pasillo_id");
  const estanteActual = (watch("estante") || "E01").trim().toUpperCase();
  const nivelActual = Number(watch("nivel") || 1);
  const codigoManual = watch("codigo_ubicacion")?.trim().toUpperCase();
  const pasilloObj = pasillos.find((p) => p.id === pasilloIdActual);
  const previewCodigo =
    codigoManual ||
    `${almacen.codigo}-${pasilloObj?.codigo || "P00"}-${estanteActual}-N${String(
      Math.max(1, nivelActual),
    ).padStart(2, "0")}`;

  const mutacion = useMutation({
    mutationFn: (valores: DatosUbicacion) =>
      ubicacionEditando
        ? almacenesService.actualizarUbicacion(ubicacionEditando.id, {
            pasillo_id: valores.pasillo_id,
            estante: valores.estante,
            nivel: valores.nivel,
            codigo_ubicacion: valores.codigo_ubicacion?.trim() || undefined,
          })
        : almacenesService.crearUbicacion({
            almacen_id: almacen.id,
            pasillo_id: valores.pasillo_id,
            estante: valores.estante,
            nivel: valores.nivel,
            codigo_ubicacion: valores.codigo_ubicacion?.trim() || undefined,
          }),
    onSuccess: (guardada) => {
      void queryClient.invalidateQueries({ queryKey: ["ubicaciones"] });
      void queryClient.invalidateQueries({ queryKey: ["almacen", almacen.id] });
      void queryClient.invalidateQueries({ queryKey: ["pasillos", almacen.id] });
      void queryClient.invalidateQueries({ queryKey: ["almacenes"] });
      notificarExito(
        ubicacionEditando
          ? `Ubicacion ${guardada.codigo_ubicacion} actualizada correctamente.`
          : `Ubicacion ${guardada.codigo_ubicacion} registrada correctamente.`,
      );
      onCerrar();
    },
  });

  return (
    <Modal
      abierto={abierto}
      titulo={ubicacionEditando ? "Editar ubicacion fisica" : "Registrar ubicacion fisica"}
      subtitulo={`Almacen ${almacen.codigo} — capacidad maxima: ${almacen.num_niveles} niveles.`}
      anchoMaximo="md"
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
        {mutacion.isError ? <ErrorAlerta error={mutacion.error} /> : null}

        <div className="rounded border border-wms-border bg-wms-canvas px-3 py-2 text-xs">
          <span className="text-wms-ink-500">Codigo resultante: </span>
          <span className="font-mono font-semibold text-wms-navy-900">
            {previewCodigo}
          </span>
        </div>

        <FormField
          id="ubi-pasillo"
          etiqueta="Pasillo"
          obligatorio
          error={errors.pasillo_id?.message}
        >
          <SelectInput
            id="ubi-pasillo"
            conError={Boolean(errors.pasillo_id)}
            {...register("pasillo_id")}
          >
            {pasillos.map((p) => (
              <option key={p.id} value={p.id}>
                {p.codigo} {p.nombre ? `— ${p.nombre}` : ""}
              </option>
            ))}
          </SelectInput>
        </FormField>

        <div className="grid grid-cols-2 gap-4">
          <FormField
            id="ubi-estante"
            etiqueta="Estante"
            obligatorio
            error={errors.estante?.message}
          >
            <TextInput
              id="ubi-estante"
              placeholder="E01"
              className="font-mono uppercase"
              conError={Boolean(errors.estante)}
              {...register("estante")}
            />
          </FormField>

          <FormField
            id="ubi-nivel"
            etiqueta={`Nivel (1-${almacen.num_niveles})`}
            obligatorio
            error={errors.nivel?.message}
          >
            <TextInput
              id="ubi-nivel"
              type="number"
              min={1}
              max={almacen.num_niveles}
              conError={Boolean(errors.nivel)}
              {...register("nivel")}
            />
          </FormField>
        </div>

        <FormField
          id="ubi-codigo"
          etiqueta="Codigo personalizado (opcional)"
          ayuda="Deja vacio para autogenerar ALM-PAS-EST-NXX."
          error={errors.codigo_ubicacion?.message}
        >
          <TextInput
            id="ubi-codigo"
            placeholder={previewCodigo}
            className="font-mono uppercase"
            conError={Boolean(errors.codigo_ubicacion)}
            {...register("codigo_ubicacion")}
          />
        </FormField>

        <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
          <Button variant="secondary" type="button" onClick={onCerrar}>
            Cancelar
          </Button>
          <Button variant="primary" type="submit" cargando={mutacion.isPending}>
            {ubicacionEditando ? "Guardar cambios" : "Registrar ubicacion"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
