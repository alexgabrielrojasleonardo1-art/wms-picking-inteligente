"""Serializadores OpenAPI para autenticacion, usuarios y roles."""

from rest_framework import serializers

from dominio.usuarios.entidades import RolUsuario


class RolRespuestaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    codigo = serializers.ChoiceField(choices=[r.value for r in RolUsuario])
    nombre = serializers.CharField()
    descripcion = serializers.CharField()
    permisos = serializers.ListField(child=serializers.CharField())
    activo = serializers.BooleanField()


class UsuarioRespuestaSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    username = serializers.CharField()
    nombres = serializers.CharField()
    apellidos = serializers.CharField()
    nombre_completo = serializers.CharField()
    correo = serializers.EmailField()
    telefono = serializers.CharField(allow_null=True)
    rol = RolRespuestaSerializer()
    activo = serializers.BooleanField()
    ultimo_acceso = serializers.CharField(allow_null=True)
    creado_en = serializers.CharField()
    actualizado_en = serializers.CharField()


class LoginRequestSerializer(serializers.Serializer):
    identificador = serializers.CharField(
        required=False,
        allow_blank=False,
        help_text="Nombre de usuario o correo electronico.",
    )
    username = serializers.CharField(
        required=False,
        allow_blank=False,
        help_text="Alias compatible para iniciar sesion con nombre de usuario.",
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        identificador = (attrs.get("identificador") or attrs.get("username") or "").strip()
        if not identificador:
            raise serializers.ValidationError(
                {"identificador": "Debes ingresar tu nombre de usuario o correo."}
            )
        attrs["identificador"] = identificador
        return attrs


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)
    usuario = UsuarioRespuestaSerializer()


class RefreshRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Opcional si se envia mediante cookie HttpOnly.",
    )


class RefreshResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)


class VerifyTokenRequestSerializer(serializers.Serializer):
    token = serializers.CharField()


class VerifyTokenResponseSerializer(serializers.Serializer):
    valido = serializers.BooleanField()


class LogoutRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Opcional cuando el refresh token se gestiona por cookie HttpOnly.",
    )


class MensajeRespuestaSerializer(serializers.Serializer):
    mensaje = serializers.CharField()


class CrearUsuarioRequestSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=50)
    nombres = serializers.CharField(max_length=100)
    apellidos = serializers.CharField(max_length=100)
    correo = serializers.EmailField(max_length=180)
    password = serializers.CharField(write_only=True, min_length=8, trim_whitespace=False)
    telefono = serializers.CharField(
        max_length=25, required=False, allow_blank=True, allow_null=True
    )
    rol_codigo = serializers.ChoiceField(
        choices=[r.value for r in RolUsuario], required=False
    )
    rol_id = serializers.UUIDField(required=False)
    activo = serializers.BooleanField(required=False, default=True)


class ActualizarUsuarioRequestSerializer(serializers.Serializer):
    nombres = serializers.CharField(max_length=100, required=False)
    apellidos = serializers.CharField(max_length=100, required=False)
    correo = serializers.EmailField(max_length=180, required=False)
    telefono = serializers.CharField(
        max_length=25, required=False, allow_blank=True, allow_null=True
    )

    def validate(self, attrs):
        campos_prohibidos = {"rol", "rol_id", "rol_codigo", "password", "is_superuser", "activo"}
        presentes = campos_prohibidos.intersection(self.initial_data.keys())
        if presentes:
            raise serializers.ValidationError(
                {
                    "no_permitidos": (
                        "Usa los endpoints dedicados para modificar rol o estado: "
                        + ", ".join(sorted(presentes))
                    )
                }
            )
        return attrs


class AsignarRolRequestSerializer(serializers.Serializer):
    rol_codigo = serializers.ChoiceField(
        choices=[r.value for r in RolUsuario], required=False
    )
    rol_id = serializers.UUIDField(required=False)

    def validate(self, attrs):
        if not attrs.get("rol_codigo") and not attrs.get("rol_id"):
            raise serializers.ValidationError(
                "Debes indicar rol_codigo o rol_id para asignar un rol."
            )
        return attrs


class ListadoUsuariosPaginadoSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pagina = serializers.IntegerField()
    tamano_pagina = serializers.IntegerField()
    total_paginas = serializers.IntegerField()
    resultados = UsuarioRespuestaSerializer(many=True)
