function generateBusinessInsights(data) {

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
            "Not enough monthly data to calculate revenue growth.";
    }

    // 2. Top Product Category
    if (data.categories.values.length > 0) {
        const maxIndex = data.categories.values.indexOf(
            Math.max(...data.categories.values)
        );

        document.getElementById("categoryInsight").textContent =
            `${data.categories.labels[maxIndex]} generates the highest revenue of R$ ${data.categories.values[maxIndex].toLocaleString()}.`;
    }

    // 3. Payment Preference
    if (data.payments.values.length > 0) {
        const maxIndex = data.payments.values.indexOf(
            Math.max(...data.payments.values)
        );

        document.getElementById("paymentInsight").textContent =
            `${data.payments.labels[maxIndex]} is the most popular payment method.`;
    }

    // 4. Delivery Performance
    const lateRate = data.kpis.late_rate;

    document.getElementById("deliveryInsight").textContent =
        lateRate > 10
        ? `${lateRate}% orders are late. Improve logistics and delivery operations.`
        : `${lateRate}% orders are late. Delivery performance is relatively good.`;

    // 5. Average Order Value
    document.getElementById("aovInsight").textContent =
        `Average customer spending per order is R$ ${data.kpis.aov.toLocaleString()}. Consider cross-selling to increase order value.`;

    // 6. Overall Business Performance
    document.getElementById("businessInsight").textContent =
        `Total revenue is R$ ${data.kpis.total_revenue.toLocaleString()} from ${data.kpis.total_orders.toLocaleString()} orders.`;
}