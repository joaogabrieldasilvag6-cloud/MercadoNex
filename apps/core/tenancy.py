"""Helpers de isolamento multi-tenant do MercadoNex.

Toda consulta operacional deve ser limitada ao mercadinho associado ao perfil
atual. Usuários sem vínculo recebem queryset vazio ou erro de permissão; nunca
há fallback para o primeiro estabelecimento cadastrado.
"""

from django.core.exceptions import PermissionDenied


def get_user_mercadinho(user):
    if not getattr(user, "is_authenticated", False):
        return None
    perfil = getattr(user, "perfil_usuario", None)
    return getattr(perfil, "mercadinho", None) if perfil else None


def require_user_mercadinho(user):
    mercadinho = get_user_mercadinho(user)
    if mercadinho is None:
        raise PermissionDenied("Seu usuário ainda não está vinculado a um mercadinho.")
    return mercadinho


def scope_queryset(queryset, user, field="mercadinho"):
    mercadinho = get_user_mercadinho(user)
    if mercadinho is None:
        return queryset.none()
    return queryset.filter(**{field: mercadinho})
