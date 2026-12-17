# Regra de responsabilidade entre Produto e Estoque

## Objetivo

Definir a responsabilidade das entidades `Produto` e `Estoque`, evitando que as duas sejam utilizadas para representar a mesma informação.

## Produto

A entidade `Produto` é responsável pelos **dados cadastrais e pelas características do produto**.

Entre os principais dados estão:

- Nome;
- Categoria;
- Descrição;
- Código;
- Marca;
- Preço de venda;
- Preço de custo;
- Status;
- Destaque.

Em resumo, `Produto` representa **o que é o produto**.

## Estoque

A entidade `Estoque` é responsável pelas **informações relacionadas à disponibilidade e ao controle do produto no estoque**.

Entre as informações relacionadas ao estoque estão:

- Quantidade disponível;
- Entradas de produtos;
- Saídas de produtos;
- Ajustes de quantidade;
- Data de entrada;
- Outras informações relacionadas à movimentação do estoque.

Em resumo, `Estoque` representa **quanto existe do produto e como essa quantidade é controlada**.

## Regra principal

A responsabilidade deve seguir a seguinte regra:

> **Produto define o que é o produto; Estoque controla quanto existe desse produto e suas movimentações.**

Dessa forma, informações cadastrais não devem ser utilizadas para controlar a quantidade disponível em estoque.

## Situação atual do projeto

Atualmente, o projeto possui o campo `quantidade` tanto em `Produto` quanto em `Estoque`.

Nesta atividade, o campo `Produto.quantidade` não será removido, pois ele ainda participa do funcionamento atual do sistema. A alteração imediata poderia afetar as funcionalidades existentes.

A separação definitiva dessas responsabilidades deverá ser realizada em uma atividade futura, após a identificação e adequação dos pontos do sistema que utilizam `Produto.quantidade`.

## Diretriz para futuras alterações

Como regra para a evolução do sistema:

- `Produto` deve concentrar os dados que identificam e descrevem o produto;
- `Estoque` deve concentrar o controle da quantidade e das movimentações;
- Deve-se evitar a duplicação de informações entre as duas entidades;
- A quantidade disponível deve ser controlada pelo estoque;
- Alterações futuras devem considerar as views, templates e demais funcionalidades que atualmente utilizam esses dados.

Essa separação tem como objetivo reduzir inconsistências e deixar mais clara a responsabilidade de cada entidade no sistema.