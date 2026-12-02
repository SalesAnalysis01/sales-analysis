
function generateBusinessInsights(data) {

    if (!data || !data.kpis) {
        console.error("Dashboard data not available");
        return;
    }

    // 1. Revenue Performance
    const monthly = data.monthly.values;

    if (monthly.length >= 2) {
        const current = monthly[monthly.length - 1];
        const previous = monthly[monthly.length - 2];

        const growth = previous > 0
            ? ((current - previous) / previous) * 100
            : 0;

        document.getElementById("revenueInsight").textContent =
            growth >= 0
            ? `Revenue increased by ${growth.toFixed(2)}% compared to the previous month.`
            : `Revenue decreased by ${Math.abs(growth).toFixed(2)}% compared to the previous month.`;
    } else {
        document.getElementById("revenueInsight").textContent =
            "Not enough monthly data available.";
    }

    // 2. Top Product Category
    if (data.categories.labels.length > 0) {
        const index = data.categories.values.indexOf(
            Math.max(...data.categories.values)
        );

        document.getElementById("categoryInsight").textContent =
            `${data.categories.labels[index]} is the top category, generating R$ ${data.categories.values[index].toLocaleString()}.`;
    }

    // 3. Payment Preference
    if (data.payments.labels.length > 0) {
        const index = data.payments.values.indexOf(
            Math.max(...data.payments.values)
        );

        document.getElementById("paymentInsight").textContent =
            `${data.payments.labels[index]} is the most preferred payment method with ${data.payments.values[index]} transactions.`;
    }

    // 4. Delivery Performance
    const late = data.kpis.late_rate;

    document.getElementById("deliveryInsight").textContent =
        `${late}% of delivered orders were late. ${
            late > 10
            ? "Improve logistics and delivery operations."
            : "Delivery performance is relatively good."
        }`;

    // 5. Average Order Value
    document.getElementById("aovInsight").textContent =
        `Average order value is R$ ${data.kpis.aov.toLocaleString()}. Consider cross-selling and product bundles to increase spending.`;

    // 6. Overall Business Performance
    document.getElementById("businessInsight").textContent =
        `Total revenue: R$ ${data.kpis.total_revenue.toLocaleString()}, generated from ${data.kpis.total_orders.toLocaleString()} orders.`;
}
