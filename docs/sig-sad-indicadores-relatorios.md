# SIG e SAD: indicadores, gráficos e relatórios

## Indicadores (SIG)

O painel mostra produtos cadastrados, saldo de estoque somado a partir de `Produto.quantidade`, produtos ativos com até cinco unidades, clientes cadastrados, valor e quantidade de vendas finalizadas no mês e saldo fiado somado dos clientes.

O limite de cinco unidades é um parâmetro de apresentação adotado para sinalizar reposição. A listagem e o relatório de estoque usam `Produto.quantidade`, definida no projeto como saldo atual do produto; o modelo `Estoque` representa registros por mercadinho/lote e não substitui esse saldo no painel.

## Apoio à decisão (SAD)

Os gráficos mostram as vendas finalizadas em cada um dos últimos 30 dias, os cinco produtos com mais unidades vendidas em vendas finalizadas, formas de pagamento no mês corrente e quantidade de vendas por situação. O painel também lista os produtos com saldo baixo e os clientes com maior saldo fiado.

Chart.js é carregado pelo CDN na página do painel, sem dependência Python adicional.

## Relatórios e exportação

Acesse **Relatórios Inteligentes** no painel ou `/relatorios/`. Há relatórios de vendas (com filtro de período), produtos, estoque, produtos mais vendidos e clientes com saldo fiado. Cada visão tem exportação CSV em UTF-8 com BOM e delimitador ponto e vírgula, adequado para planilhas em configuração regional brasileira. As rotas são protegidas por login.

## Rotas

- `GET /relatorios/`: página dos relatórios; parâmetro `tipo` aceita `vendas`, `produtos`, `estoque`, `mais_vendidos` ou `devedores`.
- `GET /relatorios/csv/`: exporta a visão; recebe os mesmos parâmetros e, em vendas, `inicio` e `fim` no formato `AAAA-MM-DD`.

Não foram adicionados modelos, migrações ou campos ao banco de dados.
