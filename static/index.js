document.addEventListener("DOMContentLoaded", () => {
    const fade_elements = document.querySelectorAll(".fade-element");

    fade_elements.forEach((element, index) => {
        setTimeout(() => {
            element.classList.add("visible");
        }, index * 200);
    });
});