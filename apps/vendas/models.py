from django.db import models
from django.conf import settings
from apps.clientes.models import Cliente
from apps.produtos.models import Produto


class Venda(models.Model):

    STATUS = [("ABERTA", "Aberta"), ("FINALIZADA", "Finalizada"), ("CANCELADA", "Cancelada"),]
    FORMA_PAGAMENTO = [
        ("DINHEIRO", "Dinheiro"), ("PIX", "Pix"),
        ("DEBITO", "Débito"), ("CREDITO", "Crédito"),
        ("CARTAO", "Cartão"), ("FIADO", "Fiado"),
    ]
    cliente = models.ForeignKey(Cliente, on_delete=models.SET_NULL, null=True, blank=True, related_name="vendas")
    mercadinho = models.ForeignKey(
        "core.Mercadinho", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vendas",
    )
    data = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS, default="ABERTA" )
    forma_pagamento = models.CharField( max_length=20, choices=FORMA_PAGAMENTO, blank=True)
    total = models.DecimalField( max_digits=10, decimal_places=2, default=0)
    desconto = models.DecimalField( max_digits=10, decimal_places=2, default=0)
    valor_final = models.DecimalField( max_digits=10,decimal_places=2, default=0)
    vencimento_fiado = models.DateField( null=True,blank=True)
    fiado_pago = models.BooleanField( default=False)
    data_pagamento_fiado = models.DateTimeField( null=True, blank=True)

    def __str__(self):
        return f"Venda #{self.id}"


class ItemVenda(models.Model):

    venda = models.ForeignKey( Venda, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey( Produto, on_delete=models.CASCADE)
    quantidade = models.PositiveIntegerField(default=1)
    preco_unitario = models.DecimalField( max_digits=10,decimal_places=2)
    subtotal = models.DecimalField( max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.produto.nome} ({self.quantidade})"



class EstornoVenda(models.Model):

    STATUS = [ ("PENDENTE", "Pendente"), ("CONCLUIDO", "Concluído"),]
    venda = models.OneToOneField( Venda, on_delete=models.PROTECT,related_name="estorno" )
    valor = models.DecimalField( max_digits=10,  decimal_places=2 )
    status = models.CharField( max_length=20,  choices=STATUS, default="PENDENTE")
    solicitado_por = models.ForeignKey(  settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,  null=True, related_name="estornos_solicitados" )
    confirmado_por = models.ForeignKey( settings.AUTH_USER_MODEL,on_delete=models.SET_NULL, null=True, blank=True, related_name="estornos_confirmados" )
    data_solicitacao = models.DateTimeField(auto_now_add=True)
    data_confirmacao = models.DateTimeField(    null=True,    blank=True)
    observacao = models.TextField(  blank=True)

    def __str__(self):
        return f"Estorno da venda #{self.venda_id} - {self.status}"
