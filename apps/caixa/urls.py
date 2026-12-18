from django.urls import path

from . import views

app_name = "caixa"

urlpatterns = [
    path("", views.caixa, name="caixa"),
    path("abrir/", views.abrir_caixa, name="abrir"),
    path("movimento/", views.movimento_caixa, name="movimento"),
    path("fechar/", views.fechar_caixa, name="fechar"),
    path("<int:pk>/", views.detalhe_caixa, name="detalhe"),
]
