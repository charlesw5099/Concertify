const user_input = document.getElementById('user_url');
const form = document.getElementById('searchform');
const display = document.getElementById('display_url');
const message = document.getElementById('message');

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const user_url = user_input.value;
    display.textContent = user_url;

    const response = await fetch("/search", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            setlistfm_url_field: user_url
        })
    });

    const result = await response.json();
    if (result.success) {
        message.textContent = result.message;
    }
});

document.addEventListener("DOMContentLoaded", () => {
    const fade_elements = document.querySelectorAll(".fade-element");

    fade_elements.forEach((element, index) => {
        setTimeout(() => {
            element.classList.add("visible");
        }, index * 200);
    });
});