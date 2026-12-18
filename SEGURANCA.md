# Segurança — MercadoNex

## Desenvolvimento local
Nada precisa ser configurado (`DEBUG` ligado, chave de desenvolvimento).

```
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Usuários são criados pelo **Django Admin** (`/admin/`): em *Users*, preencha o bloco
"Perfil de usuário" com **tipo** (Administrador / Gerente / Operador) e **mercadinho**.
Cadastre o mercadinho em *Mercadinhos* antes.

## Produção (obrigatório)
Defina as variáveis de ambiente:

| Variável | Exemplo |
|---|---|
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | chave longa e aleatória (nunca no repositório) |
| `DJANGO_ALLOWED_HOSTS` | `meumercado.com.br,www.meumercado.com.br` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://meumercado.com.br` |
| `DJANGO_BEHIND_PROXY` | `1` se estiver atrás de proxy/nginx com HTTPS |
| `DJANGO_CADASTRO_PUBLICO` | `0` (padrão). `1` libera `/cadastro/` |
| `DJANGO_CAIXA_OBRIGATORIO` | `0` (padrão). `1` só permite vender com o caixa aberto |

Gerar uma chave: `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`

Com `DJANGO_DEBUG=0` ficam ativos: cookies `Secure`, redirecionamento para HTTPS e HSTS.
Rode `python manage.py check --deploy` antes de publicar.

> A `SECRET_KEY` antiga estava no repositório. Considere-a comprometida e **não a reutilize**.

## Papéis
- **Operador:** vendas, cadastro de clientes, quitação de fiado, consulta de produtos/estoque.
- **Gerente:** tudo do operador + produtos, estoque, exclusão/edição de clientes, financeiro e relatórios.
- **Administrador:** tudo + dados do estabelecimento.
- Superusuário do Django conta como Administrador.

## Isolamento entre mercados
Produtos, clientes, vendas, estoque, financeiro, relatórios e notificações são filtrados pelo
mercadinho do usuário. **Usuário sem mercadinho não vê nada.**
Se existir mais de um mercadinho no banco na hora da migração, registros antigos sem mercado
ficam ocultos até serem atribuídos no Django Admin.

## Pendências recomendadas
- Trocar SQLite por PostgreSQL em produção.
- Servir `/media/` e `/static/` pelo servidor web (nginx) ou storage externo.
- Limite de tentativas de login usa cache local; com vários processos, configure Redis/Memcached.
- Backups do banco e monitoramento de erros.

## Caixa
- Um caixa aberto por mercado por vez (também garantido por restrição no banco).
- Operador abre, registra sangria/suprimento e fecha o **próprio** caixa; Gerente/Administrador fecham qualquer caixa e veem o histórico completo.
- Cada sangria/suprimento guarda o usuário e o horário. O fechamento guarda esperado, contado e diferença.
