from django.urls import path
from .views import *

urlpatterns = [
    path("", vendas, name="vendas"),
    path("finalizar/", finalizar_venda, name="finalizar_venda"),
    path("fiado/<int:venda_id>/quitar/", quitar_fiado, name="quitar_fiado"),
    path("<int:venda_id>/cancelar/", cancelar_venda, name="cancelar_venda"),
    path("estorno/<int:venda_id>/confirmar/",confirmar_estorno,name="confirmar_estorno"
),
]
