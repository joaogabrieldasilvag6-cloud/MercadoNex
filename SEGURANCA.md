# Segurança e configuração — MercadoNex

## Regras de acesso

- Cada perfil operacional deve estar vinculado a um único `Mercadinho`.
- O papel padrão de um perfil novo é `OPERADOR`; ele não recebe privilégios administrativos automaticamente.
- O cadastro público está desativado. A criação de contas e a associação de perfis a mercadinhos devem ser feitas pelo responsável administrativo no Django Admin.
- O usuário sem mercadinho associado não acessa dados operacionais. As consultas de clientes, produtos, vendas, estoque, compras, financeiro, relatórios e notificações usam o estabelecimento do perfil autenticado.
- Registros antigos sem mercadinho permanecem sem associação quando há mais de um estabelecimento. A associação deve ser revisada e feita manualmente pelo responsável, sem atribuição automática arbitrária.
- Exportar dados pessoais de clientes (incluindo CPF e informações de fiado) é permitido somente a `ADMINISTRADOR` e `GERENTE`.
- `OPERADOR`: realiza vendas, cadastra clientes, quita fiados e consulta produtos/estoque e o caixa.
- `GERENTE`: também gerencia produtos, clientes, estoque, compras, financeiro e relatórios.
- `ADMINISTRADOR`: possui as permissões do gerente e pode manter os dados do estabelecimento.
- Alterações de estoque são registradas pelo módulo de estoque; editar dados de produto não altera diretamente o saldo.

## Primeiro acesso administrativo

1. Configure o ambiente local e aplique as migrations.
2. Crie o superusuário com `python manage.py createsuperuser`.
3. Entre em `/admin/` e cadastre o estabelecimento em **Mercadinhos**.
4. Crie as contas dos funcionários em **Users**.
5. Crie um **Perfil de usuário** para cada conta, escolhendo o tipo e o mercadinho correto.
6. Não atribua o papel `ADMINISTRADOR` a contas comuns. Use `OPERADOR` como padrão e conceda `GERENTE` ou `ADMINISTRADOR` somente quando necessário.

O superusuário do Django é tratado como administrador. O campo `PerfilUsuario.tipo` não concede, por si só, acesso ao Django Admin; esse acesso continua sujeito às permissões `is_staff`/`is_superuser` do Django.

## Desenvolvimento local

Crie um arquivo `.env` na raiz do projeto, usando `.env.example` como referência. Gere uma chave própria:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Não publique o arquivo `.env` nem reutilize uma chave que já tenha sido exposta no histórico Git.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

O `manage.py` usa `MercadoNex.settings.dev` por padrão para desenvolvimento local.

## Produção

Configure as variáveis de ambiente abaixo antes de iniciar o servidor:

| Variável | Finalidade |
|---|---|
| `SECRET_KEY` | Chave aleatória, exclusiva e secreta; nunca use o valor de exemplo. |
| `ALLOWED_HOSTS` | Lista de hosts separados por vírgula. |
| `DATABASE_URL` | URL de conexão do PostgreSQL. |
| `CSRF_TRUSTED_ORIGINS` | Origens HTTPS confiáveis, separadas por vírgula, quando necessárias. |

Inicie a aplicação com `DJANGO_SETTINGS_MODULE=MercadoNex.settings.prod`. O módulo de produção força `DEBUG=False`, HTTPS, cookies seguros e HSTS, exige `ALLOWED_HOSTS` e `DATABASE_URL`, e rejeita a chave de exemplo ou uma chave curta.

Antes de publicar, execute:

```powershell
$env:DJANGO_SETTINGS_MODULE = "MercadoNex.settings.prod"
python manage.py check --deploy
python manage.py migrate --plan
```

Depois de revisar o plano, aplique `python manage.py migrate` no ambiente de produção.

## Observações importantes

- A chave secreta que já apareceu no histórico Git deve ser considerada comprometida. Gere uma nova chave e configure-a em todos os ambientes. A limpeza do histórico Git, se necessária, deve ser coordenada com os mantenedores; não faça force-push sem autorização.
- As migrations de backfill associam dados antigos automaticamente somente quando existe exatamente um mercadinho. Se houver mais de um, os registros sem associação permanecem pendentes de revisão manual.
- A migração de compras segue a mesma regra: associa compras antigas automaticamente apenas se existir um único mercadinho.
- CSVs de relatórios e estoque aplicam proteção contra fórmulas em células exportadas.
- A validação de sintaxe Python não substitui `manage.py check`, `makemigrations --check`, testes automatizados e testes de integração com banco de dados.
