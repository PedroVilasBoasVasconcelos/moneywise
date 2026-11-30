const fallbackCategoryColors = [
  "#8B76FF",
  "#53D6A0",
  "#55A9E8",
  "#FF7B88",
  "#F29B55",
  "#FFD84D",
  "#52C3C9",
  "#D978B7",
];
const currencyFormatter = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});
const plotConfig = {
  responsive: true,
  displaylogo: false,
  displayModeBar: false,
};

function themeColors() {
  const styles = getComputedStyle(document.documentElement);
  const color = (name) => styles.getPropertyValue(name).trim();
  return {
    ink: color("--ink"),
    muted: color("--muted"),
    surface: color("--surface"),
    line: color("--line"),
    brand: color("--brand"),
    success: color("--success"),
    danger: color("--danger"),
  };
}

function toRgba(hex, alpha) {
  const normalized = hex.replace("#", "");
  const value = Number.parseInt(normalized, 16);
  const red = (value >> 16) & 255;
  const green = (value >> 8) & 255;
  const blue = value & 255;
  return `rgba(${red}, ${green}, ${blue}, ${alpha})`;
}

function baseLayout(colors) {
  return {
    autosize: true,
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: colors.ink, family: "Inter, sans-serif", size: 12 },
    hoverlabel: {
      bgcolor: colors.surface,
      bordercolor: colors.line,
      font: { color: colors.ink, family: "Inter, sans-serif" },
    },
    xaxis: {
      color: colors.muted,
      gridcolor: colors.line,
      zerolinecolor: colors.line,
      automargin: true,
      tickfont: { color: colors.muted, size: 10 },
    },
    yaxis: {
      color: colors.muted,
      gridcolor: colors.line,
      zerolinecolor: colors.line,
      automargin: true,
      tickfont: { color: colors.muted, size: 10 },
    },
    margin: { l: 48, r: 18, t: 34, b: 42 },
  };
}

function numberValues(values) {
  return values.map((value) => {
    const number = Number(value);
    return Number.isFinite(number) ? number : 0;
  });
}

function formatMonth(month) {
  const [year, monthNumber] = month.split("-").map(Number);
  const label = new Intl.DateTimeFormat("pt-BR", {
    month: "short",
  }).format(new Date(year, monthNumber - 1, 1, 12));
  return `${label.replace(".", "")}/${String(year).slice(-2)}`;
}

function categoryColor(category, index) {
  return (
    categoryColors[category] ||
    fallbackCategoryColors[index % fallbackCategoryColors.length]
  );
}

function showEmptyChart(id, message) {
  const target = document.getElementById(id);
  if (window.Plotly) {
    Plotly.purge(target);
  }
  target.replaceChildren();
  const emptyState = document.createElement("p");
  emptyState.className = "chart-empty";
  emptyState.textContent = message;
  target.appendChild(emptyState);
}

function renderCategoryLegend(id, items) {
  const legend = document.getElementById(id);
  legend.replaceChildren();

  items.forEach((item, index) => {
    const [label, rawValue] = item;
    const value = Number(rawValue) || 0;
    const color = categoryColor(label, index);
    const entry = document.createElement("li");
    const dot = document.createElement("span");
    const name = document.createElement("span");
    const amount = document.createElement("span");

    dot.className = "legend-dot";
    dot.style.backgroundColor = color;
    dot.setAttribute("aria-hidden", "true");
    name.className = "legend-label";
    name.textContent = label;
    amount.className = "legend-value";
    amount.textContent = currencyFormatter.format(value);

    entry.append(dot, name, amount);
    legend.appendChild(entry);
  });
}

function renderDonut(chartId, legendId, rawItems, colors) {
  const items = rawItems
    .map(([label, value]) => [label, Number(value) || 0])
    .filter(([, value]) => value > 0)
    .sort((first, second) => second[1] - first[1]);
  const total = items.reduce((sum, [, value]) => sum + value, 0);

  if (!items.length) {
    document.getElementById(legendId).replaceChildren();
    showEmptyChart(chartId, "Sem dados nesta categoria no período.");
    return;
  }

  renderCategoryLegend(legendId, items);
  const labels = items.map(([label]) => label);
  const values = items.map(([, value]) => value);
  const sliceColors = labels.map(categoryColor);
  const layout = baseLayout(colors);

  Plotly.react(
    chartId,
    [
      {
        type: "pie",
        labels,
        values,
        hole: 0.7,
        sort: false,
        textinfo: "none",
        hovertemplate:
          "<b>%{label}</b><br>R$ %{value:.2f}<br>%{percent}<extra></extra>",
        marker: {
          colors: sliceColors,
          line: { color: colors.surface, width: 3 },
        },
      },
    ],
    {
      ...layout,
      showlegend: false,
      margin: { l: 4, r: 4, t: 4, b: 4 },
      annotations: [
        {
          text: currencyFormatter.format(total),
          showarrow: false,
          font: {
            color: colors.ink,
            family: "Inter, sans-serif",
            size: 13,
          },
        },
      ],
    },
    plotConfig
  );
}

function renderCharts() {
  if (!window.Plotly) {
    console.error("Plotly não foi carregado; os gráficos não podem ser exibidos.");
    document.querySelectorAll(".plot").forEach((plot) => {
      plot.textContent = "Não foi possível carregar os gráficos.";
      plot.classList.add("chart-empty");
    });
    return;
  }

  const colors = themeColors();
  const layout = baseLayout(colors);
  const monthLabels = meses.map(formatMonth);
  const incomes = numberValues(receitasMensais);
  const expenses = numberValues(despesasMensais);
  const balances = numberValues(saldosMensais);

  renderDonut(
    "graficoReceitasCategoria",
    "legendaReceitasCategoria",
    receitasPorCategoria,
    colors
  );
  renderDonut(
    "graficoDespesasCategoria",
    "legendaDespesasCategoria",
    despesasPorCategoria,
    colors
  );

  if (!monthLabels.length) {
    showEmptyChart("graficoComparativo", "Sem movimentações neste período.");
    showEmptyChart("graficoEvolucaoSaldo", "Sem movimentações neste período.");
  } else {
    Plotly.react(
      "graficoComparativo",
      [
        {
          x: monthLabels,
          y: incomes,
          name: "Receitas",
          type: "bar",
          marker: { color: colors.success, line: { width: 0 } },
          hovertemplate: "%{x}<br>Receitas: R$ %{y:.2f}<extra></extra>",
        },
        {
          x: monthLabels,
          y: expenses,
          name: "Despesas",
          type: "bar",
          marker: { color: colors.danger, line: { width: 0 } },
          hovertemplate: "%{x}<br>Despesas: R$ %{y:.2f}<extra></extra>",
        },
      ],
      {
        ...layout,
        barmode: "group",
        bargap: 0.28,
        hovermode: "x unified",
        xaxis: { ...layout.xaxis, tickangle: -20 },
        yaxis: {
          ...layout.yaxis,
          rangemode: "tozero",
          tickprefix: "R$ ",
          tickformat: ",.0f",
        },
        legend: {
          orientation: "h",
          x: 0,
          y: 1.14,
          font: { color: colors.ink },
        },
        margin: { l: 62, r: 18, t: 44, b: 56 },
      },
      plotConfig
    );

    Plotly.react(
      "graficoEvolucaoSaldo",
      [
        {
          x: monthLabels,
          y: balances,
          name: "Saldo",
          type: "scatter",
          mode: "lines+markers",
          fill: "tozeroy",
          fillcolor: toRgba(colors.brand, 0.13),
          line: { color: colors.brand, width: 3, shape: "linear" },
          marker: {
            color: colors.brand,
            size: 7,
            line: { color: colors.surface, width: 2 },
          },
          hovertemplate: "%{x}<br>Saldo: R$ %{y:.2f}<extra></extra>",
        },
      ],
      {
        ...layout,
        hovermode: "x unified",
        xaxis: { ...layout.xaxis, tickangle: -20 },
        yaxis: {
          ...layout.yaxis,
          zeroline: true,
          tickprefix: "R$ ",
          tickformat: ",.0f",
        },
        showlegend: false,
        margin: { l: 62, r: 18, t: 28, b: 56 },
      },
      plotConfig
    );
  }

  const topExpenses = top5Despesas
    .map(([title, amount, category]) => ({
      title,
      amount: Number(amount) || 0,
      category,
    }))
    .sort((first, second) => second.amount - first.amount);

  if (!topExpenses.length) {
    showEmptyChart("graficoTop5Despesas", "Nenhuma despesa neste período.");
    return;
  }

  const expenseLabels = topExpenses.map((item) => item.title);
  Plotly.react(
    "graficoTop5Despesas",
    [
      {
        y: expenseLabels,
        x: topExpenses.map((item) => item.amount),
        type: "bar",
        orientation: "h",
        marker: {
          color: topExpenses.map((item, index) =>
            categoryColor(item.category, index)
          ),
          line: { width: 0 },
        },
        customdata: topExpenses.map((item) => item.category),
        hovertemplate:
          "<b>%{y}</b><br>%{customdata}<br>R$ %{x:.2f}<extra></extra>",
      },
    ],
    {
      ...layout,
      xaxis: {
        ...layout.xaxis,
        rangemode: "tozero",
        tickprefix: "R$ ",
        tickformat: ",.0f",
      },
      yaxis: { ...layout.yaxis, autorange: "reversed" },
      showlegend: false,
      margin: { l: 150, r: 24, t: 16, b: 46 },
    },
    plotConfig
  );
}

document.addEventListener("DOMContentLoaded", () => {
  renderCharts();
  window.addEventListener("moneywise-theme-change", renderCharts);
});
