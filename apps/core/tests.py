from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.clientes.models import Cliente
from apps.core.models import Mercadinho
from apps.core.tenancy import get_user_mercadinho, scope_queryset
from apps.usuario.models import PerfilUsuario


class IsolamentoPorMercadinhoTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.mercado_a = Mercadinho.objects.create(
            nome="Mercado A", telefone="11999999999", localizacao="Rua A",
            email="a@example.com", cnpj="00.000.000/0001-00",
        )
        self.mercado_b = Mercadinho.objects.create(
            nome="Mercado B", telefone="11888888888", localizacao="Rua B",
            email="b@example.com", cnpj="11.111.111/0001-11",
        )
        self.usuario_a = self.User.objects.create_user("operador_a", password="senha-forte")
        PerfilUsuario.objects.create(usuario=self.usuario_a, mercadinho=self.mercado_a, tipo="OPERADOR")
        self.usuario_sem_mercado = self.User.objects.create_user("sem_mercado", password="senha-forte")
        self.cliente_a = Cliente.objects.create(
            mercadinho=self.mercado_a, nome="Cliente A", endereco="Rua A",
            telefone="11999999999", cpf="111.111.111-11", limite_fiado=Decimal("100.00"),
        )
        self.cliente_b = Cliente.objects.create(
            mercadinho=self.mercado_b, nome="Cliente B", endereco="Rua B",
            telefone="11888888888", cpf="222.222.222-22", limite_fiado=Decimal("100.00"),
        )

    def test_usuario_enxerga_apenas_registros_do_proprio_mercado(self):
        qs = scope_queryset(Cliente.objects.all(), self.usuario_a)
        self.assertQuerySetEqual(qs.order_by("pk"), [self.cliente_a], transform=lambda x: x)
        self.assertNotIn(self.cliente_b, qs)

    def test_usuario_sem_mercado_recebe_queryset_vazio(self):
        qs = scope_queryset(Cliente.objects.all(), self.usuario_sem_mercado)
        self.assertEqual(qs.count(), 0)
        self.assertIsNone(get_user_mercadinho(self.usuario_sem_mercado))
