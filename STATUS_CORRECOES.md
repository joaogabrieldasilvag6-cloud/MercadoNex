# MercadoNex — revisão final da terceira rodada

Esta é uma cópia de trabalho independente, extraída do ZIP fornecido. O projeto original, a branch local e o repositório remoto não foram alterados. O pacote não inclui `.git/`, `.env`, banco SQLite nem ambiente virtual.

## Regras de acesso adotadas

- Cada usuário operacional pertence a um único mercadinho.
- O perfil padrão é `OPERADOR`; nenhum usuário comum recebe privilégio administrativo automaticamente.
- O cadastro público foi desativado. A conta e o perfil devem ser criados/associados pelo responsável administrativo no Django Admin.
- Usuário sem mercadinho não acessa dados operacionais.
- Registros antigos sem mercadinho só são associados automaticamente quando existe exatamente um mercadinho. Com dois ou mais, permanecem sem vínculo para revisão manual.

## Correções aplicadas nesta rodada

### Identidade, onboarding e segurança

- `PerfilUsuario.tipo` mantém o padrão `OPERADOR`; perfil criado para superusuário recebe `ADMINISTRADOR`.
- A tela de cadastro público não cria mais contas. O fluxo de criação deve ocorrer pelo Django Admin.
- A edição/criação de dados do estabelecimento pelo perfil é restrita a administradores.
- `PerfilUsuario` e `Mercadinho` foram registrados no Django Admin para associação explícita de usuários, papéis e estabelecimentos.
- Logout passou a exigir POST e os links correspondentes foram convertidos em formulários com CSRF.
- O módulo de produção rejeita a chave de exemplo e chaves curtas.
- Removidos os logs que expunham credenciais no login na rodada anterior.

### Isolamento por mercadinho

- Criado `apps/core/tenancy.py` com funções de resolução do mercadinho e falha fechada.
- Vendas web e API filtram vendas, clientes e produtos pelo estabelecimento; criação e finalização validam relacionamentos.
- Finalização de venda pela API agora valida forma de pagamento, estoque, cliente e limite do fiado.
- Cancelamento pela API restaura estoque dentro do mesmo mercadinho e trata reversão de fiado/solicitação de estorno.
- Estoque web e API filtram produtos e movimentações; entradas, saídas e ajustes não aceitam produto de outro mercado.
- Removido o uso de `Mercadinho.objects.first()` ao registrar entrada de estoque; o lote usa o mercado do usuário.
- Relatórios e exportações passaram a usar dados do mercadinho autenticado.
- Exportação de dados pessoais de clientes foi restrita a administradores e gerentes.
- Gerenciamento de produtos, clientes, estoque, compras, financeiro e relatórios foi restrito aos papéis de gerente/administrador conforme a matriz de acesso documentada.
- Quantidade do produto deixou de ser editável diretamente na tela/API de produto; ajustes passam pelo módulo de estoque.
- Exclusão de produto passou a exigir POST com CSRF.
- Notificações são geradas apenas a partir de produtos, clientes e movimentações financeiras do mercadinho do usuário.
- Compras passaram a ter FK para `Mercadinho`, queryset de API filtrado e validação de produtos pertencentes ao mesmo estabelecimento.
- Nova migration de compras associa registros antigos somente quando há exatamente um mercadinho.
- Categorias e fornecedores da API de catálogo são filtrados pelo mercadinho.
- Dashboard e indicadores de clientes/lucro usam vendas do mercadinho atual.
- Incluída a rota web para registrar saída manual de estoque.

### Financeiro e exportações

- Finalização de vendas web e API registra o lançamento financeiro correspondente.
- Quitação de fiado atualiza o lançamento financeiro.
- Cancelamento de fiado ainda não quitado remove o contas-a-receber correspondente.
- Confirmação de estorno registra uma saída financeira, sem duplicar a mesma referência.
- CSV de estoque, financeiro e relatórios aplica proteção contra injeção de fórmulas; corrigido o BOM dos relatórios.

### Documentação e testes adicionados

- Substituído o `README.m` inválido por `README.md` em UTF-8.
- Atualizado `SEGURANCA.md` com os nomes reais das variáveis de ambiente e o fluxo de configuração inicial.
- Adicionados 16 métodos de teste automatizado, distribuídos em 6 arquivos de testes, cobrindo escopo multi-mercadinho, perfil padrão, caixa, vendas, estoque e compras.

## Revisão final do pacote

- O pacote foi limpo de arquivos temporários `.pyc` e diretórios `__pycache__`; não inclui `.env`, banco SQLite, ambiente virtual ou histórico `.git`.
- A contagem conferida no código é de **16 métodos `test_*`**, não 29.
- Não há alegação de que os 16 testes tenham sido executados nesta sessão.

## Verificações executadas

- `python -m compileall -q apps MercadoNex manage.py`: aprovado.
- `node --check` em todos os arquivos JavaScript: aprovado.
- Análise AST de todos os 156 arquivos Python: sem erros de sintaxe.
- Busca estática por `Mercadinho.objects.first()` fora das migrations: nenhuma ocorrência.
- Busca estática por atribuição literal de `SECRET_KEY` no código Python: nenhuma ocorrência.
- Busca estática por `print()` em código de aplicação: nenhuma ocorrência.

## Verificações ainda pendentes

O ambiente desta sessão não possui Django nem as dependências do projeto instaladas e não conseguiu acessar o índice de pacotes. Portanto, ainda não foi possível executar:

- `python manage.py check`;
- `python manage.py makemigrations --check`;
- `python manage.py migrate --plan` e migrations em banco real;
- testes Django/DRF adicionados;
- testes de integração de vendas, estornos, estoque, compras e permissões.

A topologia de migrations de `vendas` já contém dois ramos `0003` unidos por `0004_merge`; precisa ser confirmada pelo Django em ambiente instalado. Também é necessário conferir em banco existente se algum backfill antigo já atribuiu registros a um estabelecimento incorreto antes de esta política ser adotada.

**Status: pacote higienizado e documentação corrigida; ainda não aprovado para Pull Request. A aprovação depende da execução dos 16 testes Django, da checagem de migrações e da revisão dos dados legados em ambiente com as dependências instaladas.**
