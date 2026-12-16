
const form = document.getElementById("add-person-form");
const message = document.getElementById("form-message");
const submitButton = form.querySelector("button[type='submit']");

// Enable the registration button
submitButton.disabled = false;

// Register a new person
form.addEventListener("submit", async function (event) {

    event.preventDefault();

    message.textContent = "";
    message.className = "";

    const person = {
        personal_id: document.getElementById("personal_id").value.trim(),
        first_name: document.getElementById("first_name").value.trim(),
        middle_name: document.getElementById("middle_name").value.trim(),
        last_name: document.getElementById("last_name").value.trim(),
        occupation: document.getElementById("occupation").value.trim()
    };

    submitButton.disabled = true;
    submitButton.textContent = "Registering...";

    try {

        const response = await fetch("/api/persons", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(person)
        });

        const result = await response.json();

        if (response.ok) {

            message.textContent = "Person registered successfully!";
            message.className = "success";

            form.reset();

        } else {

            message.textContent =
                result[String(response.status)] ||
                "Unable to register person.";

            message.className = "error";
        }

    } catch (error) {

        message.textContent =
            "Unable to connect to the server.";

        message.className = "error";

    } finally {

        submitButton.disabled = false;
        submitButton.textContent = "Register person";
    }
});
