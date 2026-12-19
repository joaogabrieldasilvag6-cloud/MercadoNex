# MercadoNex

Sistema web de gestão para pequenos e médios mercadinhos, desenvolvido com Django. O projeto reúne cadastro de clientes e produtos, vendas, controle de estoque, financeiro, relatórios, notificações, compras e controle de caixa.

## Tecnologias

- Python e Django
- Django REST Framework
- drf-spectacular / Swagger UI
- Banco SQLite para desenvolvimento e PostgreSQL previsto para produção
- HTML, CSS e JavaScript

## Instalação local

1. Clone o repositório e entre na pasta do projeto.
2. Crie e ative um ambiente virtual.
3. Instale as dependências com `pip install -r requirements.txt`.
4. Copie `.env.example` para `.env` e gere uma `SECRET_KEY` exclusiva.
5. Execute `python manage.py migrate`.
6. Execute `python manage.py createsuperuser`.
7. Inicie com `python manage.py runserver`.

No PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Cole a chave gerada no arquivo `.env`. Não compartilhe nem versione esse arquivo.

## Configuração inicial

Acesse `/admin/` com o superusuário criado. Cadastre um mercadinho, crie as contas de usuário e associe cada conta a um `PerfilUsuario`, definindo o papel e o estabelecimento. O cadastro público está desativado; usuários sem mercadinho associado não acessam os dados operacionais.

## API

- Schema OpenAPI: `/api/schema/`
- Swagger UI: `/api/docs/`

## Segurança

Consulte [SEGURANCA.md](SEGURANCA.md) para regras de acesso, configuração de produção e procedimentos de associação de dados legados.

## Estado da validação

Esta cópia de trabalho contém correções em andamento. Antes de considerar a versão pronta para integração, execute as verificações Django, migrations e testes automatizados em um ambiente com todas as dependências instaladas.
