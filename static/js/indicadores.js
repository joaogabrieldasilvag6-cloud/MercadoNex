(function () {
  if (!window.Chart) return;
  const read = (id) => JSON.parse(document.getElementById(id)?.textContent || "[]");
  const daily = read("vendas-por-dia");
  const best = read("produtos-mais-vendidos");
  const payments = read("pagamentos");
  const statuses = read("situacoes");
  const colors = ["#1c8fdb", "#16a34a", "#f59e0b", "#a855f7", "#ef4444", "#14b8a6"];
  const bar = (id, labels, values, label, horizontal = false) => {
    const element = document.getElementById(id);
    if (!element) return;
    new Chart(element, { type: "bar", data: { labels, datasets: [{ label, data: values, backgroundColor: colors[0], borderRadius: 5 }] }, options: { responsive: true, maintainAspectRatio: true, indexAxis: horizontal ? "y" : "x", plugins: { legend: { display: false } } } });
  };
  bar("vendasChart", daily.map(x => x.dia), daily.map(x => x.total), "R$ vendidos");
  bar("produtosChart", best.map(x => x.nome), best.map(x => x.quantidade), "Unidades", true);
  const doughnut = (id, items) => {
    const element = document.getElementById(id);
    if (!element) return;
    new Chart(element, { type: "doughnut", data: { labels: items.map(x => x.nome), datasets: [{ data: items.map(x => x.quantidade), backgroundColor: colors }] }, options: { responsive: true, plugins: { legend: { position: "bottom" } } } });
  };
  doughnut("pagamentosChart", payments);
  doughnut("situacoesChart", statuses);
})();
