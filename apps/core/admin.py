from django.contrib import admin
from .models import Mercadinho


@admin.register(Mercadinho)
class MercadinhoAdmin(admin.ModelAdmin):
    list_display = ("nome", "cnpj", "telefone", "email")
    search_fields = ("nome", "cnpj", "email")
