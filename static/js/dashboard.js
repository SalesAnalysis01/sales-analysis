let monthlyChart, categoryChart, paymentChart;
let statesLoaded = false;

async function loadDashboard(state = "ALL") {
  try {
    const res = await fetch(`/api/dashboard-data?state=${state}`);
    const data = await res.json();

    // Populate State Dropdown once
    if (!statesLoaded) {
      const select = document.getElementById("stateFilter");
      data.states.forEach((st) => {
        const opt = document.createElement("option");
        opt.value = st;
        opt.textContent = st;
        select.appendChild(opt);
      });
      statesLoaded = true;
    }

    // Update KPI Cards
    document.getElementById("kpiRevenue").textContent = `R$ ${data.kpis.total_revenue.toLocaleString()}`;
    document.getElementById("kpiOrders").textContent = data.kpis.total_orders.toLocaleString();
    document.getElementById("kpiAov").textContent = `R$ ${data.kpis.aov.toLocaleString()}`;
    document.getElementById("kpiLate").textContent = `${data.kpis.late_rate}%`;

    // 1. Monthly Sales Line Chart
    if (monthlyChart) monthlyChart.destroy();
    monthlyChart = new Chart(document.getElementById("monthlyChart"), {
      type: "line",
      data: {
        labels: data.monthly.labels,
        datasets: [
          {
            label: "Revenue (R$)",
            data: data.monthly.values,
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.15)",
            fill: true,
            tension: 0.3,
          },
        ],
      },
      options: {
        plugins: { legend: { labels: { color: "#e2e8f0" } } },
        scales: {
          x: { ticks: { color: "#94a3b8" } },
          y: { ticks: { color: "#94a3b8" } },
        },
      },
    });

    // 2. Top 10 Categories Bar Chart
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(document.getElementById("categoryChart"), {
      type: "bar",
      data: {
        labels: data.categories.labels,
        datasets: [
          {
            label: "Revenue (R$)",
            data: data.categories.values,
            backgroundColor: "#818cf8",
          },
        ],
      },
      options: {
        indexAxis: "y",
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: "#94a3b8" } },
          y: { ticks: { color: "#94a3b8" } },
        },
      },
    });

    // 3. Payment Methods Doughnut Chart
    if (paymentChart) paymentChart.destroy();
    paymentChart = new Chart(document.getElementById("paymentChart"), {
      type: "doughnut",
      data: {
        labels: data.payments.labels,
        datasets: [
          {
            data: data.payments.values,
            backgroundColor: ["#38bdf8", "#34d399", "#fbbf24", "#f87171", "#a78bfa"],
          },
        ],
      },
      options: {
        plugins: { legend: { labels: { color: "#e2e8f0" } } },
      },
    });
  } catch (err) {
    console.error("Error loading dashboard data:", err);
  }
}

document.getElementById("stateFilter").addEventListener("change", (e) => {
  loadDashboard(e.target.value);
});

loadDashboard();
