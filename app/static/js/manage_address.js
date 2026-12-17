const searchForm = document.getElementById("address-search-form");
const searchResult = document.getElementById("search-result");
const addressSection = document.getElementById("address-section");
const addressForm = document.getElementById("address-form");

const searchButton = searchForm.querySelector("button[type='submit']");

const csrfToken = document.querySelector(
    'meta[name="csrf-token"]'
).content;

searchButton.disabled = false;

let selectedPerson = null;

searchForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const personalId = document.getElementById("personal_id").value.trim();

    selectedPerson = null;
    searchResult.textContent = "";
    addressSection.hidden = true;
    addressForm.reset();

    searchButton.disabled = true;
    searchButton.textContent = "Searching...";

    try {
        const response = await fetch(
            `/api/internal/persons/${encodeURIComponent(personalId)}`
        );

        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        const person = await response.json();

        if (response.ok) {
            selectedPerson = person;
            displayPerson(person);
        } else {
            displayError(
                person[String(response.status)] || "Person not found."
            );
        }

    } catch (error) {
        displayError("Unable to retrieve person information.");

    } finally {
        searchButton.disabled = false;
        searchButton.textContent = "Search";
    }
});


function displayPerson(person) {

    const fullName = [
        person.first_name,
        person.middle_name,
        person.last_name
    ].filter(Boolean).join(" ");

    document.getElementById("person-name").textContent = fullName;

    const fields = [
        "country",
        "municipality",
        "town",
        "postal_code",
        "street",
        "house_number"
    ];

    const saveButton = document.getElementById("save-address-button");
    const message = document.getElementById("form-message");

    message.textContent = "";
    message.className = "";

    if (person.address) {

        const address = person.address;

        document.getElementById("current-address").textContent =
            "Current address: " +
            [
                address.street,
                address.house_number,
                address.postal_code,
                address.town
            ].filter(Boolean).join(" ");

        fields.forEach(function (field) {
            document.getElementById(field).value =
                address[field] || "";
        });

        saveButton.disabled = false;

    } else {

        document.getElementById("current-address").textContent =
            "No address registered";

        addressForm.reset();

        saveButton.disabled = true;

        message.textContent =
            "This person has no registered address to update.";

        message.className = "error";
    }

    addressSection.hidden = false;
    loadAddressHistory(person.personal_id);
}


function displayError(message) {

    const errorBox = document.createElement("div");

    errorBox.className = "search-error";
    errorBox.textContent = message;

    searchResult.replaceChildren(errorBox);
}


addressForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    if (!selectedPerson || !selectedPerson.address) {
        return;
    }

    const saveButton = document.getElementById("save-address-button");
    const message = document.getElementById("form-message");

    const addressData = {
        country: document.getElementById("country").value.trim(),
        municipality: document.getElementById("municipality").value.trim(),
        town: document.getElementById("town").value.trim(),
        postal_code: document.getElementById("postal_code").value.trim(),
        street: document.getElementById("street").value.trim(),
        house_number: document.getElementById("house_number").value.trim()
    };

    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    searchButton.disabled = true;

    message.textContent = "";
    message.className = "";

    try {
        const response = await fetch(
            `/api/persons/${encodeURIComponent(selectedPerson.personal_id)}/address`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken
                },
                body: JSON.stringify(addressData)
            }
        );

        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        const result = await response.json().catch(() => null);

        if (response.ok && result?.person) {

            selectedPerson = result.person;
            displayPerson(selectedPerson);

            message.textContent = "Address successfully updated.";
            message.className = "success";

        } else {

            message.textContent =
                result?.[String(response.status)] ||
                result?.error ||
                `Unable to save address (HTTP ${response.status}).`;

            message.className = "error";
        }

    } catch (error) {

        message.textContent = "Unable to save address.";
        message.className = "error";

    } finally {

        saveButton.disabled = !selectedPerson?.address;
        saveButton.textContent = "Save address";
        searchButton.disabled = false;
    }
});


async function loadAddressHistory(personalId) {

    const historyContainer = document.getElementById("address-history");

    historyContainer.textContent = "Loading address history...";

    try {

        const response = await fetch(
            `/api/persons/${encodeURIComponent(personalId)}/address-history`
        );

        if (response.status === 401) {
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load address history");
        }

        const history = await response.json();

        if (selectedPerson?.personal_id !== personalId) {
            return;
        }

        historyContainer.textContent = "";

        if (history.length === 0) {

            historyContainer.textContent =
                "No address changes registered.";

            return;
        }

        history.forEach(function (change) {

            const card = document.createElement("div");
            card.className = "history-card";

            const date = document.createElement("p");
            date.className = "history-date";

            date.textContent = new Date(
                change.change_date
            ).toLocaleDateString("en-GB");

            const addresses = document.createElement("div");
            addresses.className = "history-addresses";

            const oldAddress = createAddressBox(
                "Previous address",
                change.old_address,
                "old-address"
            );

            const arrow = document.createElement("span");
            arrow.className = "history-arrow";
            arrow.textContent = "→";

            const newAddress = createAddressBox(
                "New address",
                change.new_address,
                "new-address"
            );

            addresses.append(oldAddress, arrow, newAddress);

            card.append(date, addresses);

            historyContainer.appendChild(card);
        });

    } catch (error) {

        if (selectedPerson?.personal_id === personalId) {
            historyContainer.textContent =
                "Unable to load address history.";
        }
    }
}


function createAddressBox(title, address, className) {

    const box = document.createElement("div");
    box.className = className;

    const heading = document.createElement("h4");
    heading.textContent = title;

    const street = document.createElement("p");
    const town = document.createElement("p");
    const municipality = document.createElement("p");
    const country = document.createElement("p");

    if (address) {

        street.textContent =
            `${address.street} ${address.house_number}`;

        town.textContent =
            `${address.postal_code} ${address.town}`;

        municipality.textContent = address.municipality;

        country.textContent = address.country;

    } else {

        street.textContent = "No address registered";
    }

    box.append(heading, street, town, municipality, country);

    return box;
}