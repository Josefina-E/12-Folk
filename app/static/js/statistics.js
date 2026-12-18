
const form = document.getElementById("statistics-form");
const result = document.getElementById("statistics-result");
const message = document.getElementById("statistics-message");
const button = form.querySelector("button");

const formatNumber = value =>
    Number(value).toLocaleString("da-DK");

form.addEventListener("submit", async function (event) {
    event.preventDefault();

    const kind = form.dataset.kind;
    const year = document.getElementById("year").value;

    result.replaceChildren();
    message.textContent = "Loading statistics...";
    button.disabled = true;

    try {
        const response = await fetch(
            `/api/statistics/${kind}?year=${year}`
        );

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

            showVehicleStatistics(data);
        } else {
            if (!data || !data.tax_by_year ||
                !data.income_distribution) {
                throw new Error("Invalid tax statistics response.");
            }

            showTaxStatistics(data, year);
        }

        if (data.source === "demo") {
            message.textContent =
                "Demo data – not official statistics.";
        }

    } catch (error) {
        message.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});


function showVehicleStatistics(data) {
    const heading = document.createElement("h2");
    heading.textContent = "Vehicle statistics";
    result.appendChild(heading);

    addRow("Total vehicles", data.total);

    // Vehicle by fuel type
    addCategory("Vehicles by fuel type", data.fuel_types);

    // Vehicle by brand
    addCategory("Vehicles by brand", data.brands);

    // Vehicle by color
    addCategory("Vehicles by color", data.colors);

    // Vehicle by manufacturer year
    addCategory("Vehicles by manufacturer year", data.manufacturer_years);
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
