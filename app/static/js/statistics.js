
const form = document.getElementById("statistics-form");
const result = document.getElementById("statistics-result");
const message = document.getElementById("statistics-message");
const button = form.querySelector("button");

const formatNumber = value =>
    Number(value).toLocaleString("da-DK");

form.addEventListener("submit", async function (event) {
    event.preventDefault();

    const kind = form.dataset.kind;
    const year = kind === "tax"
        ? document.getElementById("year").value
        : null;
    const category = kind === "vehicles"
        ? document.getElementById("statistics-type").value
        : null;

    if (kind === "vehicles" && showVehicleStatistics.chart) {
        showVehicleStatistics.chart.destroy();
        showVehicleStatistics.chart = null;
    }

    result.replaceChildren();
    message.textContent = "Loading statistics...";
    button.disabled = true;

    try {
        const url = kind === "vehicles"
            ? "/api/statistics/vehicles"
            : `/api/statistics/${kind}?year=${year}`;
        const response = await fetch(url);

        if (response.status === 401 || response.status === 403) {
            throw new Error("Access denied.");
        }

        if (!response.ok) {
            throw new Error("Could not load statistics.");
        }

        const data = await response.json();
        message.textContent = "";

        if (kind === "vehicles") {
            if (!data || typeof data.total !== "number") {
                throw new Error("Invalid vehicle statistics response.");
            }

            showVehicleStatistics(data, category);
        } else {
            if (!data || !data.tax_by_year || !data.income_distribution) {
                throw new Error("Invalid tax statistics response.");
            }

            showTaxStatistics(data, year);
        }

        if (data.source === "demo") {
            message.textContent = "Demo data – not official statistics.";
        }
    } catch (error) {
        message.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});


function showVehicleStatistics(data, category = "models") {
    if (showVehicleStatistics.chart) {
        showVehicleStatistics.chart.destroy();
        showVehicleStatistics.chart = null;
    }

    const categories = {
        models: { title: "Vehicles by model", axis: "Car model" },
        fuel_types: { title: "Vehicles by fuel type", axis: "Fuel type" },
        brands: { title: "Vehicles by brand", axis: "Brand" },
        colors: { title: "Vehicles by color", axis: "Color" },
        manufacture_years: {
            title: "Vehicles by manufacture year", axis: "Manufacture year"
        }
    };
    const selected = Object.prototype.hasOwnProperty.call(categories, category)
        ? categories[category]
        : null;

    if (!selected) {
        throw new Error("Invalid vehicle statistics category.");
    }

    const statistics = data[category];
    if (!Number.isInteger(data.total) || data.total < 0 ||
        !statistics || typeof statistics !== "object" ||
        Array.isArray(statistics)) {
        throw new Error("Invalid vehicle statistics response.");
    }

    const entries = Object.entries(statistics).sort((a, b) => {
        if (category === "manufacture_years") {
            return a[0].localeCompare(b[0], undefined, { numeric: true });
        }
        return b[1] - a[1] || a[0].localeCompare(b[0]);
    });

    if (entries.some(([, count]) => !Number.isInteger(count) || count < 0) ||
        entries.reduce((sum, [, count]) => sum + count, 0) !== data.total) {
        throw new Error("Invalid vehicle category counts.");
    }

    const heading = document.createElement("h2");
    heading.textContent = "Vehicle statistics";
    result.appendChild(heading);
    addRow("Total registered vehicles", data.total);

    if (data.total === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.textContent =
            "No registered vehicles were found for the people in the database.";
        result.appendChild(emptyMessage);
        return;
    }

    const chartHeading = document.createElement("h3");
    chartHeading.textContent = selected.title;
    result.appendChild(chartHeading);
    let chartAvailable = false;

    if (typeof Chart === "function") {
        const chartArea = document.createElement("div");
        chartArea.style.position = "relative";
        chartArea.style.width = "100%";
        chartArea.style.minWidth = "0";
        chartArea.style.height = `${Math.max(320, entries.length * 28)}px`;

        const canvas = document.createElement("canvas");
        canvas.setAttribute("role", "img");
        canvas.setAttribute("aria-label", selected.title);
        chartArea.appendChild(canvas);
        result.appendChild(chartArea);

        try {
            showVehicleStatistics.chart = new Chart(canvas, {
                type: "bar",
                data: {
                    labels: entries.map(([label]) => label),
                    datasets: [{
                        label: "Registered vehicles",
                        data: entries.map(([, count]) => count),
                        backgroundColor: "#2563eb",
                        borderWidth: 1
                    }]
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            title: { display: true, text: "Number of vehicles" }
                        },
                        y: {
                            ticks: { autoSkip: false },
                            title: { display: true, text: selected.axis }
                        }
                    }
                }
            });
            chartAvailable = true;
        } catch (error) {
            chartArea.remove();
        }
    }

    if (!chartAvailable) {
        const chartMessage = document.createElement("p");
        chartMessage.textContent =
            "Chart unavailable. Category counts are listed below.";
        result.appendChild(chartMessage);
    }

    addCategory(`${selected.title} — counts`, Object.fromEntries(entries));
}



function addCategory(title, statistics) {
    const heading = document.createElement("h3");
    heading.textContent = title;
    result.appendChild(heading);

    const entries = Object.entries(statistics || {});

    if (entries.length === 0) {
        addRow("No data available", 0);
        return;
    }

    for (const [label, count] of entries) {
        addRow(label, count);
    }
}

function showTaxStatistics(data, year) {
    const heading = document.createElement("h2");
    heading.textContent = "Tax statistics";
    result.appendChild(heading);

    // Card 1: Total tax
    const taxCard = document.createElement("div");
    taxCard.className = "statistics-card";

    const taxHeading = document.createElement("h3");
    taxHeading.textContent = "Total tax";
    taxCard.appendChild(taxHeading);

    const chart = document.createElement("canvas");
    chart.style.width = "100%";
    chart.style.maxHeight = "350px";
    taxCard.appendChild(chart);

    result.appendChild(taxCard);

    new Chart(chart, {
        type: "line",
        data: {
            labels: data.tax_by_year.map(item => item.year),
            datasets: [{
                label: "Total tax (DKK)",
                data: data.tax_by_year.map(item => item.total_tax),
                borderWidth: 2,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: true }
            },
            scales: {
                y: { beginAtZero: true }
            }
        }
    });

    // Card 2: Income distribution
    const incomeCard = document.createElement("div");
    incomeCard.className = "statistics-card";

    const incomeHeading = document.createElement("h3");
    incomeHeading.textContent = `Income distribution (${year})`;
    incomeCard.appendChild(incomeHeading);

    const table = document.createElement("table");
    table.className = "statistics-table";

    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    const incomeHeader = document.createElement("th");
    incomeHeader.textContent = "Income band";

    const countHeader = document.createElement("th");
    countHeader.textContent = "Number of persons";

    headerRow.append(incomeHeader, countHeader);
    thead.appendChild(headerRow);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");

    for (const item of data.income_distribution) {
        const row = document.createElement("tr");

        const band = document.createElement("td");
        band.textContent = item.income_band;

        const count = document.createElement("td");
        count.textContent = formatNumber(item.person_count);

        row.append(band, count);
        tbody.appendChild(row);
    }

    table.appendChild(tbody);
    incomeCard.appendChild(table);

    result.appendChild(incomeCard);
}

function addRow(label, value, unit = "") {
    const row = document.createElement("div");
    row.className = "person-detail-row";

    const name = document.createElement("span");
    name.textContent = label;

    const number = document.createElement("strong");
    number.textContent = formatNumber(value) + unit;

    row.append(name, number);
    result.appendChild(row);
}
