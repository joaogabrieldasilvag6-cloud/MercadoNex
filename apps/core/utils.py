import re
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.core.exceptions import PermissionDenied
from django.core.files.images import get_image_dimensions

ADMIN = "ADMINISTRADOR"
GERENTE = "GERENTE"
OPERADOR = "OPERADOR"

EXTENSOES_IMAGEM = (".jpg", ".jpeg", ".png", ".gif", ".webp")


def get_perfil(user):
    if not getattr(user, "is_authenticated", False):
        return None
    try:
        return user.perfil_usuario
    except Exception:
        return None


def get_mercadinho(user):
    """Mercadinho vinculado ao perfil do usuário (ou None)."""
    perfil = get_perfil(user)
    return perfil.mercadinho if perfil else None


def escopo(queryset, user, campo="mercadinho"):
    """Restringe o queryset ao mercado do usuário. Sem mercado => nada (falha fechada)."""
    mercadinho = get_mercadinho(user)
    if mercadinho is None:
        return queryset.none()
    return queryset.filter(**{campo: mercadinho})


def tipo_usuario(user):
    if getattr(user, "is_superuser", False):
        return ADMIN
    perfil = get_perfil(user)
    return perfil.tipo if perfil else OPERADOR


def papel_required(*tipos):
    """Exige que o usuário tenha um dos papéis informados (superusuário sempre passa)."""
    def decorador(view):
        @wraps(view)
        def interno(request, *args, **kwargs):
            if not request.user.is_authenticated:
                from django.contrib.auth.views import redirect_to_login
                return redirect_to_login(request.get_full_path())
            if tipo_usuario(request.user) not in tipos:
                raise PermissionDenied("Você não tem permissão para acessar este recurso.")
            return view(request, *args, **kwargs)
        return interno
    return decorador


def validar_imagem(arquivo, max_mb=5):
    """Retorna uma mensagem de erro (str) ou None se a imagem for válida."""
    if arquivo.size > max_mb * 1024 * 1024:
        return f"A imagem deve ter no máximo {max_mb} MB."
    nome = (arquivo.name or "").lower()
    if not nome.endswith(EXTENSOES_IMAGEM):
        return "Formato não permitido. Use JPG, PNG, GIF ou WEBP."
    try:
        largura, altura = get_image_dimensions(arquivo)
        arquivo.seek(0)
    except Exception:
        return "Não foi possível validar essa imagem."
    if not largura or not altura:
        return "O arquivo enviado não é uma imagem válida."
    return None


_NUMERO = re.compile(r"^[-+]?[\d.,]+$")


def celula_csv_segura(valor):
    """Evita injeção de fórmulas ao abrir CSV no Excel/Sheets (=, +, -, @ no início do texto)."""
    if isinstance(valor, str) and valor[:1] in ("=", "+", "-", "@", "\t", "\r") and not _NUMERO.match(valor):
        return "'" + valor
    return valor


def parse_valor(texto):
    """Converte '10', '10.5', '10,50' ou '1.234,50' em Decimal (ou None se inválido)."""
    t = (texto or "").strip().replace("R$", "").replace(" ", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        valor = Decimal(t)
    except InvalidOperation:
        return None
    if not valor.is_finite():
        return None
    return valor.quantize(Decimal("0.01"))
