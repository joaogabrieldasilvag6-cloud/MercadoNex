from django.contrib import admin

from .models import MovimentoCaixa, SessaoCaixa


class MovimentoInline(admin.TabularInline):
    model = MovimentoCaixa
    extra = 0
    readonly_fields = ("tipo", "valor", "motivo", "usuario", "criado_em")
    can_delete = False


@admin.register(SessaoCaixa)
class SessaoCaixaAdmin(admin.ModelAdmin):
    list_display = ("id", "mercadinho", "aberto_por", "aberto_em", "status", "valor_esperado", "valor_contado", "diferenca")
    list_filter = ("status", "mercadinho")
    inlines = [MovimentoInline]
