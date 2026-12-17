const form = document.getElementById("add-person-form");
const message = document.getElementById("form-message");
const submitButton = form.querySelector("button[type='submit']");

const csrfToken = document.querySelector(
    'meta[name="csrf-token"]'
).content;

submitButton.disabled = false;

form.addEventListener("submit", async function (event) {
    event.preventDefault();

    message.textContent = "";
    message.className = "";

    const person = {
        personal_id: document.getElementById("personal_id").value.trim(),
        first_name: document.getElementById("first_name").value.trim(),
        middle_name: document.getElementById("middle_name").value.trim(),
        last_name: document.getElementById("last_name").value.trim(),
        gender: document.getElementById("gender").value,
        date_of_birth: document.getElementById("date_of_birth").value
            .split("-").reverse().join("-"),
        place_of_birth: document.getElementById("place_of_birth").value.trim(),
        occupation: document.getElementById("occupation").value.trim(),

        address: {
            country: document.getElementById("country").value.trim(),
            municipality: document.getElementById("municipality").value.trim(),
            town: document.getElementById("town").value.trim(),
            postal_code: document.getElementById("postal_code").value.trim(),
            street: document.getElementById("street").value.trim(),
            house_number: document.getElementById("house_number").value.trim()
        }
    };

    submitButton.disabled = true;
    submitButton.textContent = "Registering...";

    try {
        const response = await fetch("/api/persons", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken
            },
            body: JSON.stringify(person)
        });

        const result = await response.json().catch(() => null);

        if (response.ok) {
            message.textContent =
                "Person and address registered successfully!";

            message.className = "success";
            form.reset();

        } else if (response.status === 401) {
            window.location.href = "/login";

        } else {
            message.textContent =
                result?.[String(response.status)] ||
                `Unable to register person (HTTP ${response.status}).`;

            message.className = "error";
        }

    } catch (error) {
        message.textContent = "Unable to connect to the server.";
        message.className = "error";
        console.error(error);

    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Register person";
    }
});