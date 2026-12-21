"""Paginacion estandar para listados operativos de la API."""

from __future__ import annotations

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class PaginacionEstandar(PageNumberPagination):
    """Formato uniforme de paginacion con metadatos explicitos."""

    page_query_param = "pagina"
    page_size_query_param = "tamano_pagina"
    page_size = 20
    max_page_size = 100

    def get_paginated_response(self, data: list) -> Response:
        return Response(
            {
                "total": self.page.paginator.count,
                "pagina": self.page.number,
                "tamano_pagina": self.get_page_size(self.request),
                "total_paginas": self.page.paginator.num_pages,
                "resultados": data,
            }
        )
