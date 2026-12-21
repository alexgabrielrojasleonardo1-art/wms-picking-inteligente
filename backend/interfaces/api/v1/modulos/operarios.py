"""Rutas de consulta de operarios para planificacion de picking."""

from django.urls import path
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied

from dominio.usuarios.entidades import RolUsuario
from infraestructura.persistencia.usuarios_models import UsuarioORM
from interfaces.api.utilidades import obtener_actor_dominio


class OperariosDisponiblesView(APIView):
    """Lista datos mínimos de operarios para usuarios que pueden asignar picking."""

    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = obtener_actor_dominio(request)
        if not actor.tiene_permiso("picking.gestionar"):
            raise PermissionDenied("No tienes permiso para consultar operarios disponibles.")
        operarios = UsuarioORM.objects.filter(
            rol__codigo=RolUsuario.OPERARIO.value,
            is_active=True,
        ).only("id", "username", "nombres", "apellidos").order_by("username")
        return Response(
            [
                {
                    "id": str(operario.id),
                    "username": operario.username,
                    "nombre_completo": operario.nombre_completo,
                }
                for operario in operarios
            ]
        )


urlpatterns = [
    path("disponibles/", OperariosDisponiblesView.as_view(), name="operarios-disponibles"),
]
