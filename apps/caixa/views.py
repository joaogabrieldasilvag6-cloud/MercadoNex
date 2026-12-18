from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.models import Mercadinho
from apps.core.utils import (
    ADMIN, GERENTE, escopo, get_mercadinho, parse_valor, tipo_usuario,
)

from .models import MovimentoCaixa, SessaoCaixa
from .services import resumo, sessao_aberta

LIMITE_VALOR = Decimal("1000000.00")


def _eh_gestor(user):
    return tipo_usuario(user) in (ADMIN, GERENTE)


def _pode_ver(user, sessao):
    return _eh_gestor(user) or sessao.aberto_por_id == user.id


@login_required
def caixa(request):
    mercadinho = get_mercadinho(request.user)
    contexto = {"mercadinho": mercadinho, "pode_gerir": _eh_gestor(request.user)}

    if mercadinho is None:
        contexto["sem_mercado"] = True
        return render(request, "privado/caixa.html", contexto)

    sessao = sessao_aberta(mercadinho)
    if sessao:
        contexto.update({
            "sessao": sessao,
            "resumo": resumo(sessao),
            "movimentos": sessao.movimentos.select_related("usuario"),
            "pode_fechar": _pode_ver(request.user, sessao),
        })

    fechados = SessaoCaixa.objects.filter(
        mercadinho=mercadinho, status=SessaoCaixa.Status.FECHADO
    ).select_related("aberto_por", "fechado_por")
    if not contexto["pode_gerir"]:
        fechados = fechados.filter(aberto_por=request.user)
    contexto["historico"] = fechados[:15]

    return render(request, "privado/caixa.html", contexto)


@login_required
@require_POST
def abrir_caixa(request):
    mercadinho = get_mercadinho(request.user)
    if mercadinho is None:
        messages.error(request, "Seu usuário não está vinculado a um mercado.")
        return redirect("caixa:caixa")

    valor = parse_valor(request.POST.get("valor_abertura") or "0")
    if valor is None or valor < 0 or valor > LIMITE_VALOR:
        messages.error(request, "Informe um valor de abertura válido.")
        return redirect("caixa:caixa")

    try:
        with transaction.atomic():
            # Trava o mercado para impedir duas aberturas simultâneas.
            Mercadinho.objects.select_for_update().get(pk=mercadinho.pk)
            if sessao_aberta(mercadinho):
                messages.error(request, "Já existe um caixa aberto neste mercado.")
                return redirect("caixa:caixa")
            SessaoCaixa.objects.create(
                mercadinho=mercadinho,
                aberto_por=request.user,
                valor_abertura=valor,
                observacao=request.POST.get("observacao", "").strip()[:500],
            )
    except IntegrityError:
        messages.error(request, "Já existe um caixa aberto neste mercado.")
        return redirect("caixa:caixa")

    messages.success(request, "Caixa aberto com sucesso.")
    return redirect("caixa:caixa")


@login_required
@require_POST
def movimento_caixa(request):
    mercadinho = get_mercadinho(request.user)
    sessao = sessao_aberta(mercadinho)
    if sessao is None:
        messages.error(request, "Abra o caixa antes de registrar sangria ou suprimento.")
        return redirect("caixa:caixa")

    tipo = (request.POST.get("tipo") or "").upper()
    valor = parse_valor(request.POST.get("valor"))
    motivo = (request.POST.get("motivo") or "").strip()

    if tipo not in MovimentoCaixa.Tipo.values:
        messages.error(request, "Tipo de movimento inválido.")
    elif valor is None or valor <= 0 or valor > LIMITE_VALOR:
        messages.error(request, "Informe um valor válido, maior que zero.")
    elif not motivo:
        messages.error(request, "Informe o motivo do movimento.")
    elif tipo == MovimentoCaixa.Tipo.SANGRIA and valor > resumo(sessao)["esperado"]:
        messages.error(request, "A sangria não pode ser maior que o dinheiro disponível no caixa.")
    else:
        MovimentoCaixa.objects.create(
            sessao=sessao, tipo=tipo, valor=valor, motivo=motivo[:200], usuario=request.user,
        )
        messages.success(request, "Movimento registrado.")

    return redirect("caixa:caixa")


@login_required
@require_POST
def fechar_caixa(request):
    mercadinho = get_mercadinho(request.user)
    contado = parse_valor(request.POST.get("valor_contado"))
    if contado is None or contado < 0 or contado > LIMITE_VALOR:
        messages.error(request, "Informe o valor contado no caixa para fechar.")
        return redirect("caixa:caixa")

    with transaction.atomic():
        sessao = (
            SessaoCaixa.objects.select_for_update()
            .filter(mercadinho=mercadinho, status=SessaoCaixa.Status.ABERTO)
            .first()
            if mercadinho else None
        )
        if sessao is None:
            messages.error(request, "Não há caixa aberto para fechar.")
            return redirect("caixa:caixa")
        if not _pode_ver(request.user, sessao):
            raise PermissionDenied("Somente quem abriu o caixa ou um gerente pode fechá-lo.")

        sessao.fechado_em = timezone.now()
        totais = resumo(sessao)
        sessao.valor_esperado = totais["esperado"]
        sessao.valor_contado = contado
        sessao.diferenca = contado - totais["esperado"]
        sessao.fechado_por = request.user
        sessao.status = SessaoCaixa.Status.FECHADO
        observacao = request.POST.get("observacao", "").strip()[:500]
        if observacao:
            sessao.observacao = (sessao.observacao + "\n" + observacao).strip()
        sessao.save()

    if sessao.diferenca == 0:
        messages.success(request, "Caixa fechado sem diferenças.")
    elif sessao.diferenca > 0:
        messages.warning(request, f"Caixa fechado com sobra de R$ {sessao.diferenca:.2f}.")
    else:
        messages.warning(request, f"Caixa fechado com falta de R$ {abs(sessao.diferenca):.2f}.")
    return redirect("caixa:detalhe", pk=sessao.pk)


@login_required
def detalhe_caixa(request, pk):
    sessao = get_object_or_404(
        escopo(SessaoCaixa.objects.select_related("aberto_por", "fechado_por"), request.user),
        pk=pk,
    )
    if not _pode_ver(request.user, sessao):
        raise PermissionDenied("Você não tem permissão para ver este caixa.")

    return render(request, "privado/caixa_detalhe.html", {
        "sessao": sessao,
        "resumo": resumo(sessao),
        "movimentos": sessao.movimentos.select_related("usuario"),
    })
