"""Excepciones especificas del modulo de usuarios y autenticacion."""

from dominio.shared.excepciones import (
    ConflictoEstadoError,
    EntidadNoEncontradaError,
    ErrorDominio,
    PermisoDenegadoError,
    ReglaNegocioError,
    ValidacionDominioError,
)


class ErrorDominioUsuarios(ErrorDominio):
    """Excepcion base para reglas del dominio de usuarios."""

    codigo_por_defecto = "ERROR_USUARIOS"


class ValidacionUsuarioError(ValidacionDominioError):
    """Datos de usuario invalidos segun las reglas del dominio."""

    codigo_por_defecto = "VALIDACION_USUARIO"


class UsuarioNoEncontradoError(EntidadNoEncontradaError):
    """El usuario solicitado no existe o fue eliminado logicamente."""

    codigo_por_defecto = "USUARIO_NO_ENCONTRADO"


class RolNoEncontradoError(EntidadNoEncontradaError):
    """El rol solicitado no existe en el sistema."""

    codigo_por_defecto = "ROL_NO_ENCONTRADO"


class UsuarioDuplicadoError(ConflictoEstadoError):
    """El nombre de usuario o correo electronico ya esta registrado."""

    codigo_por_defecto = "USUARIO_DUPLICADO"


class CredencialesInvalidasError(ErrorDominioUsuarios):
    """Credenciales de autenticacion incorrectas o inexistentes."""

    codigo_por_defecto = "CREDENCIALES_INVALIDAS"


class TokenInvalidoError(ErrorDominioUsuarios):
    """El token JWT es invalido, expiro o fue revocado."""

    codigo_por_defecto = "TOKEN_INVALIDO"


class UsuarioInactivoError(PermisoDenegadoError):
    """Un usuario inactivo o eliminado no puede iniciar sesion ni operar."""

    codigo_por_defecto = "USUARIO_INACTIVO"


class EscalamientoPrivilegiosError(PermisoDenegadoError):
    """Operacion bloqueada por intentar exceder o escalar privilegios."""

    codigo_por_defecto = "ESCALAMIENTO_PRIVILEGIOS"


class AutoOperacionNoPermitidaError(ReglaNegocioError):
    """Impide operaciones peligrosas sobre la propia cuenta (auto-desactivacion o auto-rol)."""

    codigo_por_defecto = "AUTO_OPERACION_NO_PERMITIDA"


class UltimoAdministradorError(ReglaNegocioError):
    """Impide dejar el sistema sin al menos un usuario ADMINISTRADOR activo."""

    codigo_por_defecto = "ULTIMO_ADMINISTRADOR"
