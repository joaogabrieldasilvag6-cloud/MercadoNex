from django.urls import path
from .views import estoque, registrar_entrada, registrar_saida, ajustar_estoque, exportar_csv

urlpatterns = [
    path("", estoque, name="estoque"),
    path("registrar-entrada/", registrar_entrada, name="estoque_registrar_entrada"),
    path("registrar-saida/", registrar_saida, name="estoque_registrar_saida"),
    path("ajustar/", ajustar_estoque, name="estoque_ajustar"),
    path("exportar/", exportar_csv, name="estoque_exportar"),
]
