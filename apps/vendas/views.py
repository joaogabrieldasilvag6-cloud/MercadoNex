from django.shortcuts import render
from django.conf import settings
from .models import Venda, ItemVenda
from apps.clientes.models import Cliente
from apps.produtos.models import Produto
from apps.estoque.models import MovimentacaoEstoque
from apps.core.tenancy import get_user_mercadinho, require_user_mercadinho
from apps.vendas.models import EstornoVenda
from apps.financeiro.models import Movimentacao
from apps.financeiro.services import registrar_venda, registrar_quitacao_fiado
from django.core.exceptions import PermissionDenied
from django.http import Http404

import json
import logging
from decimal import Decimal, InvalidOperation
from datetime import timedelta
from django.db import transaction
from django.db.models import Sum

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.utils import timezone

logger = logging.getLogger(__name__)


@login_required
def vendas(request):
    mercadinho = get_user_mercadinho(request.user)
    clientes = Cliente.objects.filter(mercadinho=mercadinho).order_by("nome") if mercadinho else Cliente.objects.none()
    produtos = Produto.objects.filter(mercadinho=mercadinho, status=True).order_by("nome") if mercadinho else Produto.objects.none()

    categorias = list(
        Produto.objects.filter(mercadinho=mercadinho, status=True).exclude(categoria="").values_list(
            "categoria", flat=True
        ).distinct().order_by("categoria")
    ) if mercadinho else []

    hoje = timezone.localdate()
    vendas_hoje = Venda.objects.filter(mercadinho=mercadinho, status="FINALIZADA", data__date=hoje) if mercadinho else Venda.objects.none()

    faturamento_hoje = vendas_hoje.aggregate(
        total=Sum("valor_final")
    )["total"] or Decimal("0.00")

    itens_hoje = ItemVenda.objects.filter(
        venda__in=vendas_hoje
    ).aggregate(total=Sum("quantidade"))["total"] or 0

    emojis = {
        "bebidas": "🥤", "mercearia": "🛒", "padaria": "🥖",
        "higiene": "🧴", "limpeza": "🧹", "frios": "🧀",
        "laticínios": "🥛", "laticinios": "🥛", "carnes": "🥩",
        "hortifruti": "🥬", "frutas": "🍎", "verduras": "🥬",
        "doces": "🍫", "congelados": "🧊", "pet": "🐾",
        "outros": "📦",
    }

    for produto in produtos:
        produto.emoji = emojis.get(
            produto.categoria.strip().lower(),
            "🛒"
        )

    estornos = EstornoVenda.objects.filter(venda__mercadinho=mercadinho).select_related(
        "venda",
        "solicitado_por",
        "confirmado_por"
    ).order_by("-data_solicitacao") if mercadinho else EstornoVenda.objects.none()

    historico_vendas = Venda.objects.filter(mercadinho=mercadinho).select_related("cliente").prefetch_related("itens__produto").order_by("-data") if mercadinho else Venda.objects.none()

    return render(request, "privado/vendas.html", {
        "clientes": clientes,
        "produtos": produtos,
        "categorias": categorias,
        "faturamento_hoje": faturamento_hoje,
        "vendas_hoje": vendas_hoje.count(),
        "itens_hoje": itens_hoje,
        "estornos": estornos,
        "historico_vendas": historico_vendas,
    })


@login_required
@require_POST
@transaction.atomic
def finalizar_venda(request):
    try:
        mercadinho = require_user_mercadinho(request.user)
        if getattr(settings, "CAIXA_OBRIGATORIO", False):
            from apps.caixa.services import sessao_aberta
            if sessao_aberta(mercadinho) is None:
                return JsonResponse({"sucesso": False, "erro": "Abra o caixa antes de finalizar vendas."}, status=400)
        dados = json.loads(request.body or "{}")
        itens_recebidos = dados.get("itens") or []
        forma_pagamento = str(dados.get("forma_pagamento") or "").upper()
        cliente_id = dados.get("cliente")

        formas_validas = {"PIX", "DEBITO", "CREDITO", "DINHEIRO", "FIADO"}
        if forma_pagamento not in formas_validas:
            return JsonResponse({"sucesso": False, "erro": "Forma de pagamento inválida."}, status=400)
        if not itens_recebidos:
            return JsonResponse({"sucesso": False, "erro": "O carrinho está vazio."}, status=400)

        try:
            desconto_percentual = Decimal(str(dados.get("desconto_percentual", 0)))
        except (InvalidOperation, TypeError):
            return JsonResponse({"sucesso": False, "erro": "Desconto inválido."}, status=400)
        if not 0 <= desconto_percentual <= 100:
            return JsonResponse({"sucesso": False, "erro": "O desconto deve estar entre 0% e 100%."}, status=400)

        cliente = None
        if cliente_id not in (None, "", 0, "0"):
            cliente = get_object_or_404(Cliente.objects.select_for_update(), pk=cliente_id, mercadinho=mercadinho)

        # Fiado exige cliente e usa o limite/saldo cadastrados no cliente.
        if forma_pagamento == "FIADO":
            if cliente is None:
                return JsonResponse({"sucesso": False, "erro": "Para vender fiado, selecione um cliente."}, status=400)
            if not cliente.ativo_fiado:
                return JsonResponse({"sucesso": False, "erro": "O fiado deste cliente está desativado."}, status=400)

        itens_normalizados = {}
        for item in itens_recebidos:
            try:
                produto_id = int(item.get("id"))
                quantidade = int(item.get("quantidade"))
            except (TypeError, ValueError, AttributeError):
                return JsonResponse({"sucesso": False, "erro": "Item de venda inválido."}, status=400)
            if quantidade <= 0:
                return JsonResponse({"sucesso": False, "erro": "A quantidade deve ser maior que zero."}, status=400)
            itens_normalizados[produto_id] = itens_normalizados.get(produto_id, 0) + quantidade

        produtos_bloqueados = {}
        subtotal = Decimal("0.00")
        for produto_id, quantidade in itens_normalizados.items():
            produto = Produto.objects.select_for_update().filter(pk=produto_id, mercadinho=mercadinho, status=True).first()
            if not produto:
                return JsonResponse({"sucesso": False, "erro": f"Produto #{produto_id} não está disponível."}, status=400)
            if quantidade > produto.quantidade:
                return JsonResponse({"sucesso": False, "erro": f"Estoque insuficiente para {produto.nome}. Disponível: {produto.quantidade}."}, status=400)
            preco = Decimal(produto.preco_venda)
            subtotal += preco * quantidade
            produtos_bloqueados[produto_id] = produto

        desconto_valor = (subtotal * desconto_percentual / Decimal("100")).quantize(Decimal("0.01"))
        valor_final = (subtotal - desconto_valor).quantize(Decimal("0.01"))

        valor_recebido = None
        if forma_pagamento == "DINHEIRO":
            try:
                valor_recebido = Decimal(str(dados.get("valor_recebido", 0)))
            except (InvalidOperation, TypeError):
                return JsonResponse({"sucesso": False, "erro": "Valor recebido inválido."}, status=400)
            if valor_recebido < valor_final:
                return JsonResponse({"sucesso": False, "erro": "O valor recebido é menor que o total da venda."}, status=400)

        # Verificação do limite de crédito do fiado antes de gravar a venda.
        novo_saldo_fiado = None
        if forma_pagamento == "FIADO":
            saldo_atual = Decimal(cliente.saldo_fiado or 0)
            limite = Decimal(cliente.limite_fiado or 0)
            novo_saldo_fiado = (saldo_atual + valor_final).quantize(Decimal("0.01"))
            if novo_saldo_fiado > limite:
                disponivel = max(Decimal("0.00"), limite - saldo_atual).quantize(Decimal("0.01"))
                return JsonResponse({
                    "sucesso": False,
                    "erro": f"Limite de fiado excedido. Saldo atual: R$ {saldo_atual:.2f}. Disponível: R$ {disponivel:.2f}.",
                }, status=400)

        venda = Venda.objects.create(
            mercadinho=mercadinho,
            cliente=cliente,
            status="FINALIZADA",
            forma_pagamento=forma_pagamento,
            total=subtotal.quantize(Decimal("0.01")),
            desconto=desconto_valor,
            valor_final=valor_final,
            vencimento_fiado=(timezone.localdate() + timedelta(days=30)) if forma_pagamento == "FIADO" else None,
            fiado_pago=(forma_pagamento != "FIADO"),
        )


        for produto_id, quantidade in itens_normalizados.items():
            produto = produtos_bloqueados[produto_id]
            preco = Decimal(produto.preco_venda)

            ItemVenda.objects.create(
                venda=venda,
                produto=produto,
                quantidade=quantidade,
                preco_unitario=preco,
                subtotal=(preco * quantidade).quantize(Decimal("0.01")),
            )

            # Registra o estoque antes da venda
            estoque_anterior = produto.quantidade

            # Atualiza o estoque
            produto.quantidade -= quantidade

            produto.save(
                update_fields=["quantidade", "data_atualizacao"]
            )

            # Registra a saída no histórico de movimentações
            MovimentacaoEstoque.objects.create(
                produto=produto,
                tipo="saida",
                quantidade=quantidade,
                estoque_anterior=estoque_anterior,
                estoque_novo=produto.quantidade,
                usuario=request.user,
                venda_id=venda.id,
                observacao=f"Saída referente à venda #{venda.id}"
            )


        # A dívida do cliente é atualizada somente depois que a venda e os itens foram criados.
        if forma_pagamento == "FIADO":
            cliente.saldo_fiado = novo_saldo_fiado
            cliente.save(update_fields=["saldo_fiado"])

        registrar_venda(venda)

        resposta = {
            "sucesso": True,
            "venda_id": venda.id,
            "total": str(venda.total),
            "desconto": str(venda.desconto),
            "valor_final": str(venda.valor_final),
            "forma_pagamento": forma_pagamento,
        }
        if valor_recebido is not None:
            resposta["valor_recebido"] = str(valor_recebido.quantize(Decimal("0.01")))
            resposta["troco"] = str((valor_recebido - valor_final).quantize(Decimal("0.01")))
        if forma_pagamento == "FIADO":
            resposta["saldo_fiado_anterior"] = str(Decimal(cliente.saldo_fiado) - valor_final)
            resposta["novo_saldo_fiado"] = str(cliente.saldo_fiado)
            resposta["limite_fiado"] = str(cliente.limite_fiado)
        return JsonResponse(resposta)

    except json.JSONDecodeError:
        return JsonResponse({"sucesso": False, "erro": "Dados da venda inválidos."}, status=400)
    except PermissionDenied:
        return JsonResponse({"sucesso": False, "erro": "Seu usuário não está vinculado a um mercadinho."}, status=403)
    except Http404:
        return JsonResponse({"sucesso": False, "erro": "Cliente não encontrado neste mercadinho."}, status=404)
    except Exception:
        logger.exception("Falha inesperada ao finalizar venda")
        return JsonResponse({"sucesso": False, "erro": "Não foi possível finalizar a venda. Tente novamente."}, status=500)




@login_required
@require_POST
@transaction.atomic
def quitar_fiado(request, venda_id):
    mercadinho = require_user_mercadinho(request.user)
    venda = get_object_or_404(
        Venda.objects.select_for_update(),
        pk=venda_id,
        mercadinho=mercadinho,
        forma_pagamento="FIADO",
        status="FINALIZADA",
    )

    if venda.fiado_pago:
        return JsonResponse({"sucesso": False, "erro": "Esta dívida já foi quitada."}, status=400)

    cliente = venda.cliente
    if cliente is None:
        return JsonResponse({"sucesso": False, "erro": "A venda não possui cliente vinculado."}, status=400)

    saldo_atual = Decimal(cliente.saldo_fiado or 0)
    novo_saldo = max(Decimal("0.00"), saldo_atual - Decimal(venda.valor_final or 0))

    cliente.saldo_fiado = novo_saldo
    cliente.save(update_fields=["saldo_fiado"])

    venda.fiado_pago = True
    venda.data_pagamento_fiado = timezone.now()
    venda.save(update_fields=["fiado_pago", "data_pagamento_fiado"])
    registrar_quitacao_fiado(venda)

    return JsonResponse({
        "sucesso": True,
        "venda_id": venda.id,
        "cliente": cliente.nome,
        "valor_pago": str(venda.valor_final),
        "novo_saldo_fiado": str(novo_saldo),
    })




@login_required
@require_POST
@transaction.atomic
def cancelar_venda(request, venda_id):
    mercadinho = require_user_mercadinho(request.user)
    venda = get_object_or_404(
        Venda.objects.select_for_update(),
        pk=venda_id,
        mercadinho=mercadinho,
    )

    if venda.status == "CANCELADA":
        messages.warning(request, "Esta venda já foi cancelada.")
        return redirect("vendas")

    if venda.status != "FINALIZADA":
        messages.error(
            request,
            "Somente vendas finalizadas podem ser canceladas."
        )
        return redirect("vendas")

    # Verifica e bloqueia o cliente quando houver reversão de fiado.
    cliente = None
    novo_saldo_fiado = None

    if venda.forma_pagamento == "FIADO" and not venda.fiado_pago:

        if not venda.cliente_id:
            messages.error(
                request,
                "Não foi possível cancelar: a venda fiada não possui cliente."
            )
            return redirect("vendas")

        cliente = get_object_or_404(
            Cliente.objects.select_for_update(),
            pk=venda.cliente_id, mercadinho=mercadinho
        )

        saldo_atual = Decimal(cliente.saldo_fiado)
        valor_venda = Decimal(venda.valor_final)

        if saldo_atual < valor_venda:
            messages.error(
                request,
                "Não foi possível reverter o fiado: "
                "o saldo atual do cliente é inferior ao valor da venda."
            )
            return redirect("vendas")

        novo_saldo_fiado = (
            saldo_atual - valor_venda
        ).quantize(Decimal("0.01"))

    # Recupera os itens da venda.
    itens = list(venda.itens.all())

    # Bloqueia os produtos em ordem de identificação.
    produto_ids = [item.produto_id for item in itens]

    produtos = {
        produto.pk: produto
        for produto in Produto.objects.select_for_update()
        .filter(pk__in=produto_ids, mercadinho=mercadinho)
        .order_by("pk")
    }

    if len(produtos) != len(set(produto_ids)):
        messages.error(
            request,
            "Não foi possível cancelar: um ou mais produtos não foram encontrados."
        )
        return redirect("vendas")

    # Devolve os produtos ao estoque.
    for item in itens:
        produto = produtos[item.produto_id]

        estoque_anterior = produto.quantidade
        produto.quantidade += item.quantidade

        produto.save(update_fields=[
            "quantidade",
            "data_atualizacao"
        ])

        MovimentacaoEstoque.objects.create(
            produto=produto,
            tipo="devolucao",
            quantidade=item.quantidade,
            estoque_anterior=estoque_anterior,
            estoque_novo=produto.quantidade,
            usuario=request.user,
            venda_id=venda.id,
            observacao=(
                f"Devolução referente ao cancelamento da venda #{venda.id}"
            )
        )

    # Reverte o saldo do fiado ainda não quitado.
    if novo_saldo_fiado is not None:
        cliente.saldo_fiado = novo_saldo_fiado
        cliente.save(update_fields=["saldo_fiado"])

    # Remove o contas-a-receber quando o fiado ainda não foi quitado.
    precisa_estorno = venda.forma_pagamento != "FIADO" or venda.fiado_pago
    if venda.forma_pagamento == "FIADO" and not venda.fiado_pago:
        Movimentacao.objects.filter(venda=venda, mercadinho=mercadinho).delete()

    # Solicita estorno para pagamentos já realizados.
    if precisa_estorno:
        EstornoVenda.objects.get_or_create(
            venda=venda,
            defaults={
                "valor": venda.valor_final,
                "status": "PENDENTE",
                "solicitado_por": request.user,
                "observacao": (
                    f"Estorno referente ao cancelamento da venda #{venda.id}."
                )
            }
        )

    # Atualiza o status da venda.
    venda.status = "CANCELADA"
    venda.save(update_fields=["status"])

    messages.success(
        request,
        f"Venda #{venda.id} cancelada e estoque atualizado com sucesso."
    )

    return redirect("vendas")



@login_required
@require_POST
@transaction.atomic
def confirmar_estorno(request, venda_id):
    mercadinho = require_user_mercadinho(request.user)
    estorno = get_object_or_404(
        EstornoVenda.objects.select_for_update().select_related("venda"),
        venda_id=venda_id, venda__mercadinho=mercadinho
    )

    if estorno.venda.status != "CANCELADA":
        messages.error(
            request,
            "Não é possível confirmar o estorno: a venda não está cancelada."
        )
        return redirect("vendas")

    if estorno.status == "CONCLUIDO":
        messages.warning(
            request,
            "Este estorno já foi confirmado."
        )
        return redirect("vendas")

    if estorno.status != "PENDENTE":
        messages.error(
            request,
            "O estorno não está em situação pendente."
        )
        return redirect("vendas")

    estorno.status = "CONCLUIDO"
    estorno.confirmado_por = request.user
    estorno.data_confirmacao = timezone.now()

    estorno.save(update_fields=[
        "status",
        "confirmado_por",
        "data_confirmacao"
    ])

    referencia_estorno = f"Estorno venda #{estorno.venda_id}"
    if not Movimentacao.objects.filter(
        mercadinho=mercadinho, tipo=Movimentacao.Tipo.SAIDA, referencia=referencia_estorno
    ).exists():
        Movimentacao.objects.create(
            mercadinho=mercadinho,
            venda=estorno.venda,
            tipo=Movimentacao.Tipo.SAIDA,
            descricao=referencia_estorno,
            categoria="Estornos",
            valor=estorno.valor,
            data=timezone.localdate(),
            status=Movimentacao.Status.PAGA,
            referencia=referencia_estorno,
            observacao=estorno.observacao,
        )

    messages.success(
        request,
        f"Estorno da venda #{venda_id} confirmado com sucesso."
    )

    return redirect("vendas")
