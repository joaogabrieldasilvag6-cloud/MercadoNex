from django.contrib.auth import get_user_model
from django.test import TestCase

from .views import obter_perfil


class PerfilUsuarioTests(TestCase):
    def test_novo_perfil_comum_nao_recebe_papel_administrativo(self):
        user = get_user_model().objects.create_user("novo_operador", password="senha-forte")
        perfil = obter_perfil(user)
        self.assertEqual(perfil.tipo, "OPERADOR")
        self.assertIsNone(perfil.mercadinho)

    def test_superusuario_recebe_papel_administrativo(self):
        user = get_user_model().objects.create_superuser("root", "root@example.com", "senha-forte")
        perfil = obter_perfil(user)
        self.assertEqual(perfil.tipo, "ADMINISTRADOR")
