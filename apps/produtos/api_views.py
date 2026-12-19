from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Produto
from .api_serializers import ProdutoAPISerializer
from apps.core.utils import escopo, get_mercadinho, tipo_usuario, ADMIN, GERENTE
from rest_framework.exceptions import PermissionDenied


class ProdutoAPIViewSet(viewsets.ModelViewSet):
    queryset = Produto.objects.none()

    def get_queryset(self):
        return escopo(Produto.objects.all(), self.request.user).order_by("-id")

    def _exigir_gestor(self):
        if tipo_usuario(self.request.user) not in (ADMIN, GERENTE):
            raise PermissionDenied("Somente gerentes e administradores podem alterar produtos.")

    def perform_create(self, serializer):
        self._exigir_gestor()
        mercadinho = get_mercadinho(self.request.user)
        if mercadinho is None:
            raise PermissionDenied("Usuário sem mercadinho vinculado.")
        serializer.save(mercadinho=mercadinho)
    def perform_update(self, serializer):
        self._exigir_gestor()
        serializer.save()

    def perform_destroy(self, instance):
        self._exigir_gestor()
        instance.delete()

    serializer_class = ProdutoAPISerializer
    permission_classes = [IsAuthenticated]
