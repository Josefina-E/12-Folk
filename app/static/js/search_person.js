const searchForm = document.getElementById("search-form");
const searchResult = document.getElementById("search-result");
const searchButton = searchForm.querySelector("button[type='submit']");

// Enable search button
searchButton.disabled = false;

searchForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const personalId = document.getElementById("personal-id").value.trim();

    searchResult.textContent = "";
    searchButton.disabled = true;
    searchButton.textContent = "Searching...";

    try {

        const response = await fetch(
            `/api/internal/persons/${encodeURIComponent(personalId)}`
        );

        const person = await response.json();

        if (response.ok) {

            displayPerson(person);

        } else {

            displayError(
                person[String(response.status)] ||
                "Unable to find person."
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

    searchResult.innerHTML = `
        <div class="person-result">

            <h2 class="person-name"></h2>

            <p class="person-id"></p>

            <div class="person-details"></div>

        </div>
    `;

    const fullName = [
        person.first_name,
        person.middle_name,
        person.last_name
    ].filter(Boolean).join(" ");

    searchResult.querySelector(".person-name").textContent = fullName;

    searchResult.querySelector(".person-id").textContent =
        "Personal ID: " + person.personal_id;

    const details = searchResult.querySelector(".person-details");

    const address = person.address
        ? [
            person.address.street,
            person.address.house_number,
            person.address.postal_code,
            person.address.town
          ].filter(Boolean).join(" ")
        : "No address registered";
            const birthDate = person.date_of_birth
        ? person.date_of_birth.split("-").reverse().join("/")
        : "Not registered";

    const fields = [
        ["First name", person.first_name],
        ["Middle name", person.middle_name],
        ["Last name", person.last_name],
        ["Gender", person.gender],
        ["Date of birth", birthDate],
        ["Country of origin", person.place_of_birth],
        ["Occupation", person.occupation],
        ["Address", address]
    ];

    fields.forEach(function ([label, value]) {

        const row = document.createElement("div");
        row.className = "person-detail-row";

        const fieldLabel = document.createElement("span");
        fieldLabel.textContent = label;

        const fieldValue = document.createElement("strong");
        fieldValue.textContent = value || "Not registered";

        row.append(fieldLabel, fieldValue);
        details.appendChild(row);
    });
}


function displayError(message) {

    const errorBox = document.createElement("div");

    errorBox.className = "search-error";
    errorBox.textContent = message;

    searchResult.replaceChildren(errorBox);
}