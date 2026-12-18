from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from .models import MovimentoCaixa, SessaoCaixa

ZERO = Decimal("0.00")
ORDEM_FORMAS = ["DINHEIRO", "PIX", "DEBITO", "CREDITO", "CARTAO", "FIADO"]


def sessao_aberta(mercadinho):
    if mercadinho is None:
        return None
    return SessaoCaixa.objects.filter(
        mercadinho=mercadinho, status=SessaoCaixa.Status.ABERTO
    ).first()


def resumo(sessao):
    """Totais do caixa: vendas por forma de pagamento e dinheiro esperado na gaveta."""
    from apps.vendas.models import Venda  # import tardio evita dependência circular

    fim = sessao.fechado_em or timezone.now()
    vendas = Venda.objects.filter(
        mercadinho=sessao.mercadinho,
        status="FINALIZADA",
        data__gte=sessao.aberto_em,
        data__lte=fim,
    )
    agrupado = {
        linha["forma_pagamento"]: linha
        for linha in vendas.values("forma_pagamento").annotate(
            total=Sum("valor_final"), qtd=Count("id")
        )
    }
    rotulos = dict(Venda.FORMA_PAGAMENTO)

    por_forma = []
    for forma in ORDEM_FORMAS:
        linha = agrupado.get(forma)
        if linha is None and forma == "CARTAO":
            continue  # forma legada: só aparece se houver vendas
        por_forma.append({
            "forma": forma,
            "rotulo": rotulos.get(forma, forma),
            "total": (linha["total"] if linha else ZERO) or ZERO,
            "qtd": linha["qtd"] if linha else 0,
        })

    movimentos = MovimentoCaixa.objects.filter(sessao=sessao)
    suprimentos = movimentos.filter(tipo=MovimentoCaixa.Tipo.SUPRIMENTO).aggregate(t=Sum("valor"))["t"] or ZERO
    sangrias = movimentos.filter(tipo=MovimentoCaixa.Tipo.SANGRIA).aggregate(t=Sum("valor"))["t"] or ZERO
    vendas_dinheiro = (agrupado.get("DINHEIRO") or {}).get("total") or ZERO

    return {
        "abertura": sessao.valor_abertura,
        "vendas_dinheiro": vendas_dinheiro,
        "suprimentos": suprimentos,
        "sangrias": sangrias,
        "esperado": sessao.valor_abertura + vendas_dinheiro + suprimentos - sangrias,
        "por_forma": por_forma,
        "total_vendas": sum((item["total"] for item in por_forma), ZERO),
        "qtd_vendas": sum(item["qtd"] for item in por_forma),
    }
