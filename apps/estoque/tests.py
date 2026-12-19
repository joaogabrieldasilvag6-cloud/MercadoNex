from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.core.models import Mercadinho
from apps.produtos.models import Produto
from apps.usuario.models import PerfilUsuario


class EstoqueIsolamentoTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = Mercadinho.objects.create(nome="A", telefone="11999999999", localizacao="Rua A", email="a@x.com", cnpj="00.000.000/0001-00")
        self.b = Mercadinho.objects.create(nome="B", telefone="11888888888", localizacao="Rua B", email="b@x.com", cnpj="11.111.111/0001-11")
        self.usuario = User.objects.create_user("op", password="senha-forte")
        PerfilUsuario.objects.create(usuario=self.usuario, mercadinho=self.a, tipo="GERENTE")
        self.produto_b = Produto.objects.create(mercadinho=self.b, nome="Produto B", categoria="Mercearia", codigo="B1", preco_venda=Decimal("10.00"), quantidade=10)

    def test_nao_altera_estoque_de_outro_mercado(self):
        self.client.force_login(self.usuario)
        resposta = self.client.post(reverse("estoque_registrar_entrada"), {"produto_id": self.produto_b.pk, "quantidade": "5"})
        self.assertEqual(resposta.status_code, 404)
        self.produto_b.refresh_from_db()
        self.assertEqual(self.produto_b.quantidade, 10)
