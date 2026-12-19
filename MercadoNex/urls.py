"""
URL configuration for MercadoNex project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.authtoken.views import obtain_auth_token
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    path('clientes/', include('apps.clientes.urls')),
    path('produtos/', include('apps.produtos.urls')),
    path('vendas/', include('apps.vendas.urls')),
    path('relatorios/', include('apps.relatorios.urls')),
    path("configuracoes/", include("apps.configuracoes.urls")),
    path('perfil/', include('apps.usuario.urls')),
    path("financeiro/", include("apps.financeiro.urls")),
    path('estoque/', include('apps.estoque.urls')),
    path('notificacoes/', include('apps.notificacoes.urls')),
    path('caixa/', include('apps.caixa.urls')),

    path('api/token/', obtain_auth_token, name='api_token'),
    path('api/clientes/', include('apps.clientes.api_urls')),
    path('api/produtos/', include('apps.produtos.api_urls')),
    path('api/categorias/', include('apps.produtos.api_categorias_urls')),
    path('api/fornecedores/', include('apps.produtos.api_fornecedores_urls')),
    path('api/estoque/', include('apps.estoque.api_urls')),
    path('api/compras/', include('apps.compras.api_urls')),
    path('api/vendas/', include('apps.vendas.api_urls')),

    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)