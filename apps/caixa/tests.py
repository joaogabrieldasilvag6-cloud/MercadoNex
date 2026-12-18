import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.core.models import Mercadinho
from apps.produtos.models import Produto
from apps.usuario.models import PerfilUsuario

from .models import MovimentoCaixa, SessaoCaixa
from .services import resumo


def _mercado(nome, cnpj):
    return Mercadinho.objects.create(
        nome=nome, telefone="11999999999", localizacao="Rua",
        email=f"{nome}@x.com", cnpj=cnpj,
    )


class CaixaTests(TestCase):
    def setUp(self):
        self.a = _mercado("A", "00.000.000/0001-00")
        self.b = _mercado("B", "11.111.111/0001-11")
        User = get_user_model()
        self.op1 = User.objects.create_user("op1", password="x")
        PerfilUsuario.objects.create(usuario=self.op1, mercadinho=self.a, tipo="OPERADOR")
        self.op2 = User.objects.create_user("op2", password="x")
        PerfilUsuario.objects.create(usuario=self.op2, mercadinho=self.a, tipo="OPERADOR")
        self.gerente = User.objects.create_user("ger", password="x")
        PerfilUsuario.objects.create(usuario=self.gerente, mercadinho=self.a, tipo="GERENTE")
        self.outro = User.objects.create_user("outro", password="x")
        PerfilUsuario.objects.create(usuario=self.outro, mercadinho=self.b, tipo="ADMINISTRADOR")
        self.produto = Produto.objects.create(
            mercadinho=self.a, nome="Arroz", categoria="M", codigo="A1",
            preco_venda=Decimal("10"), quantidade=100,
        )

    def _abrir(self, valor="50,00"):
        return self.client.post(reverse("caixa:abrir"), {"valor_abertura": valor})

    def _vender(self, forma):
        payload = {"itens": [{"id": self.produto.id, "quantidade": 2}], "forma_pagamento": forma}
        if forma == "DINHEIRO":
            payload["valor_recebido"] = "50"
        return self.client.post(
            reverse("finalizar_venda"), data=json.dumps(payload), content_type="application/json"
        )

    def test_abrir_e_nao_permitir_segundo_caixa(self):
        self.client.force_login(self.op1)
        self._abrir()
        self._abrir("10,00")
        self.assertEqual(SessaoCaixa.objects.filter(mercadinho=self.a).count(), 1)
        self.assertEqual(SessaoCaixa.objects.get().valor_abertura, Decimal("50.00"))

    def test_esperado_considera_so_dinheiro_sangria_e_suprimento(self):
        self.client.force_login(self.op1)
        self._abrir("50,00")
        self.assertEqual(self._vender("DINHEIRO").status_code, 200)   # +20
        self.assertEqual(self._vender("PIX").status_code, 200)        # não entra na gaveta
        self.client.post(reverse("caixa:movimento"), {"tipo": "SUPRIMENTO", "valor": "30,00", "motivo": "troco"})
        self.client.post(reverse("caixa:movimento"), {"tipo": "SANGRIA", "valor": "40,00", "motivo": "cofre"})
        dados = resumo(SessaoCaixa.objects.get())
        self.assertEqual(dados["vendas_dinheiro"], Decimal("20.00"))
        self.assertEqual(dados["total_vendas"], Decimal("40.00"))
        self.assertEqual(dados["esperado"], Decimal("60.00"))  # 50 + 20 + 30 - 40

    def test_sangria_maior_que_o_caixa_e_recusada(self):
        self.client.force_login(self.op1)
        self._abrir("50,00")
        self.client.post(reverse("caixa:movimento"), {"tipo": "SANGRIA", "valor": "500,00", "motivo": "x"})
        self.assertEqual(MovimentoCaixa.objects.count(), 0)

    def test_fechamento_calcula_diferenca(self):
        self.client.force_login(self.op1)
        self._abrir("50,00")
        self._vender("DINHEIRO")  # esperado 70
        r = self.client.post(reverse("caixa:fechar"), {"valor_contado": "65,00"})
        sessao = SessaoCaixa.objects.get()
        self.assertRedirects(r, reverse("caixa:detalhe", args=[sessao.pk]))
        self.assertEqual(sessao.status, "FECHADO")
        self.assertEqual(sessao.valor_esperado, Decimal("70.00"))
        self.assertEqual(sessao.diferenca, Decimal("-5.00"))

    def test_fechar_exige_valor_contado(self):
        self.client.force_login(self.op1)
        self._abrir()
        self.client.post(reverse("caixa:fechar"), {"valor_contado": ""})
        self.assertEqual(SessaoCaixa.objects.get().status, "ABERTO")

    def test_outro_operador_nao_fecha_caixa_alheio_mas_gerente_fecha(self):
        self.client.force_login(self.op1)
        self._abrir()
        self.client.force_login(self.op2)
        r = self.client.post(reverse("caixa:fechar"), {"valor_contado": "50"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(SessaoCaixa.objects.get().status, "ABERTO")
        self.client.force_login(self.gerente)
        self.client.post(reverse("caixa:fechar"), {"valor_contado": "50"})
        self.assertEqual(SessaoCaixa.objects.get().status, "FECHADO")

    def test_detalhe_respeita_mercado_e_dono(self):
        self.client.force_login(self.op1)
        self._abrir()
        sessao = SessaoCaixa.objects.get()
        self.client.force_login(self.outro)
        self.assertEqual(self.client.get(reverse("caixa:detalhe", args=[sessao.pk])).status_code, 404)
        self.client.force_login(self.op2)
        self.assertEqual(self.client.get(reverse("caixa:detalhe", args=[sessao.pk])).status_code, 403)
        self.client.force_login(self.gerente)
        self.assertEqual(self.client.get(reverse("caixa:detalhe", args=[sessao.pk])).status_code, 200)

    @override_settings(CAIXA_OBRIGATORIO=True)
    def test_venda_exige_caixa_aberto_quando_obrigatorio(self):
        self.client.force_login(self.op1)
        self.assertEqual(self._vender("PIX").status_code, 400)
        self._abrir()
        self.assertEqual(self._vender("PIX").status_code, 200)

    def test_pagina_do_caixa_carrega(self):
        self.client.force_login(self.op1)
        self.assertEqual(self.client.get(reverse("caixa:caixa")).status_code, 200)
        self._abrir()
        self.assertEqual(self.client.get(reverse("caixa:caixa")).status_code, 200)
