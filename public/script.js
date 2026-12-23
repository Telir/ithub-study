const DEMO_USER = { email: "demo@igroteka.ru", password: "demo1234" };

const counter = document.getElementById("counter");
const loginForm = document.getElementById("login-form");
const loginResult = document.getElementById("login-result");
const profile = document.getElementById("profile-fields");
const themeToggle = document.getElementById("theme-toggle");

const selected = new Set();

for (const card of document.querySelectorAll(".product-card")) {
    const title = card.querySelector("h3").textContent;
    const button = card.querySelector(".button");
    button.addEventListener("click", () => {
        if (selected.has(title)) {
            selected.delete(title);
            button.textContent = "Взять в аренду";
        } else {
            selected.add(title);
            button.textContent = "Убрать";
        }
        counter.textContent = `Выбрано игр: ${selected.size}`;
    });
}

loginForm.addEventListener("submit", event => {
    event.preventDefault();
    const { email, password } = loginForm.elements;
    const isCorrect = email.value === DEMO_USER.email && password.value === DEMO_USER.password;
    loginResult.textContent = isCorrect ? `Вы вошли как ${email.value}` : "Вход невозможен: неверная почта или пароль";
});

profile.addEventListener("dblclick", event => {
    const paragraph = event.target.closest("[data-field]");
    if (!paragraph) {
        return;
    }
    const input = document.createElement("multiline" in paragraph.dataset ? "textarea" : "input");
    input.value = paragraph.textContent;
    paragraph.replaceWith(input);
    input.focus();

    input.addEventListener("keydown", keyEvent => {
        if (keyEvent.key === "Enter" && !keyEvent.shiftKey) {
            keyEvent.preventDefault();
            input.blur();
        }
    });
    input.addEventListener("blur", () => {
        paragraph.textContent = input.value.trim();
        input.replaceWith(paragraph);
    });
});

themeToggle.checked = localStorage.getItem("theme") === "dark";
themeToggle.addEventListener("change", () => {
    localStorage.setItem("theme", themeToggle.checked ? "dark" : "light");
});
