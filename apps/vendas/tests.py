import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.core.models import Mercadinho
from apps.produtos.models import Produto
from apps.usuario.models import PerfilUsuario
from .models import Venda


class VendaIsolamentoTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.mercado_a = Mercadinho.objects.create(nome="A", telefone="11999999999", localizacao="Rua A", email="a@x.com", cnpj="00.000.000/0001-00")
        self.mercado_b = Mercadinho.objects.create(nome="B", telefone="11888888888", localizacao="Rua B", email="b@x.com", cnpj="11.111.111/0001-11")
        self.usuario = User.objects.create_user("op", password="senha-forte")
        PerfilUsuario.objects.create(usuario=self.usuario, mercadinho=self.mercado_a, tipo="OPERADOR")
        self.produto_b = Produto.objects.create(mercadinho=self.mercado_b, nome="Produto B", categoria="Mercearia", codigo="B1", preco_venda=Decimal("10.00"), quantidade=10)

    def test_nao_vende_produto_de_outro_mercado(self):
        self.client.force_login(self.usuario)
        resposta = self.client.post(
            reverse("finalizar_venda"),
            data=json.dumps({"itens": [{"id": self.produto_b.pk, "quantidade": 1}], "forma_pagamento": "PIX"}),
            content_type="application/json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(Venda.objects.count(), 0)
        self.produto_b.refresh_from_db()
        self.assertEqual(self.produto_b.quantidade, 10)
