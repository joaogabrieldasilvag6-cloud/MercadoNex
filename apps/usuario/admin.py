from django.contrib import admin
from .models import PerfilUsuario


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "nome_completo", "tipo", "mercadinho", "data_cadastro")
    list_filter = ("tipo", "mercadinho")
    search_fields = ("usuario__username", "usuario__email", "nome_completo")
    autocomplete_fields = ("usuario", "mercadinho")
