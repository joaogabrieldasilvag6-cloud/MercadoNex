from django.utils import timezone

from .models import Movimentacao

FORMAS_PAGAMENTO = {
    "DINHEIRO": "Dinheiro",
    "PIX": "Pix",
    "DEBITO": "Débito",
    "CREDITO": "Crédito",
    "CARTAO": "Cartão",
    "FIADO": "Fiado",
}


def _descricao(venda):
    texto = f"Venda #{venda.pk}"
    if venda.cliente_id:
        texto += f" — {venda.cliente.nome}"
    return texto[:150]


def registrar_venda(venda):
    """Cria o lançamento financeiro de uma venda finalizada (uma única vez).

    - À vista: entrada PAGA na data da venda.
    - Fiado: entrada A_VENCER (conta a receber) até o cliente quitar.
    """
    existente = Movimentacao.objects.filter(venda=venda).first()
    if existente:
        return existente

    fiado = venda.forma_pagamento == "FIADO"
    return Movimentacao.objects.create(
        mercadinho=venda.mercadinho,
        venda=venda,
        tipo=Movimentacao.Tipo.ENTRADA,
        descricao=_descricao(venda),
        categoria="Vendas",
        valor=venda.valor_final,
        data=timezone.localdate(),
        data_vencimento=venda.vencimento_fiado if fiado else None,
        forma_pagamento=FORMAS_PAGAMENTO.get(venda.forma_pagamento, ""),
        status=Movimentacao.Status.A_VENCER if fiado else Movimentacao.Status.PAGA,
        referencia=f"Venda #{venda.pk}",
    )


def registrar_quitacao_fiado(venda):
    """Marca como recebida a entrada do fiado. A data passa a ser a do recebimento."""
    mov = registrar_venda(venda)
    if mov.status != Movimentacao.Status.PAGA:
        mov.status = Movimentacao.Status.PAGA
        mov.data = timezone.localdate()
        mov.save(update_fields=["status", "data", "atualizado_em"])
    return mov
