const form = document.getElementById("statistics-form");
const result = document.getElementById("statistics-result");
const message = document.getElementById("statistics-message");
const button = form.querySelector("button");

const formatNumber = value =>
    Number(value).toLocaleString("en-GB");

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

        if (!data || data.period !== year) {
            message.textContent =
                "No statistics available for the selected year.";
            return;
        }

        message.textContent = "";

        const heading = document.createElement("h2");
        heading.textContent = `Statistics for ${data.period}`;
        result.appendChild(heading);

        if (kind === "vehicles") {
            addRow("Total vehicles", data.total);

            for (const [fuel, count] of Object.entries(data.fuel_types)) {
                addRow(fuel, count);
            }
        } else {
            addRow("Average income", data.average_income, " DKK");
            addRow("Total income", data.total_income, " DKK");
            addRow("Total tax", data.total_tax, " DKK");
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