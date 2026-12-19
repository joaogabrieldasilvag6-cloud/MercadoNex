from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.core.models import Mercadinho
from apps.usuario.models import PerfilUsuario
from .models import Compra


class CompraIsolamentoAPITests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = Mercadinho.objects.create(nome="A", telefone="11999999999", localizacao="Rua A", email="a@x.com", cnpj="00.000.000/0001-00")
        self.b = Mercadinho.objects.create(nome="B", telefone="11888888888", localizacao="Rua B", email="b@x.com", cnpj="11.111.111/0001-11")
        self.usuario = User.objects.create_user("op", password="senha-forte")
        PerfilUsuario.objects.create(usuario=self.usuario, mercadinho=self.a, tipo="OPERADOR")
        Compra.objects.create(mercadinho=self.a, fornecedor="Fornecedor A")
        Compra.objects.create(mercadinho=self.b, fornecedor="Fornecedor B")
        self.api = APIClient()
        self.api.force_authenticate(self.usuario)

    def test_api_lista_apenas_compras_do_mercado_do_usuario(self):
        resposta = self.api.get(reverse("api-compras-list"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]["fornecedor"], "Fornecedor A")
