const games = document.getElementById("games");
const loginForm = document.getElementById("login-form");
const loginResult = document.getElementById("login-result");
const profileSection = document.getElementById("profile");
const profile = document.getElementById("profile-fields");
const themeToggle = document.getElementById("theme-toggle");

let user = null;

async function request(method, path, body) {
    const response = await fetch(path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: body && JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error);
    }
    return data;
}

async function loadGames() {
    const list = await request("GET", "/api/games");
    games.innerHTML = list.map(game => `
        <article class="product-card">
            <img src="images/${game.image}" alt="Коробка игры «${game.title}»">
            <div class="product-body">
                <h3>${game.title}</h3>
                <p class="muted">${game.category}, игроков: ${game.players}, ${game.minutes} мин</p>
                <p class="price">${game.price_per_day} ₽ за сутки</p>
                <button class="button">Взять в аренду</button>
            </div>
        </article>`).join("");
}

function showProfile() {
    profileSection.hidden = false;
    for (const paragraph of profile.querySelectorAll("[data-field]")) {
        paragraph.textContent = user[paragraph.dataset.field];
    }
}

loginForm.addEventListener("submit", async event => {
    event.preventDefault();
    const account = Object.fromEntries(new FormData(loginForm));
    try {
        user = await request("POST", "/api/login", account);
        user.password = account.password;
        loginResult.textContent = `Вы вошли как ${user.name}`;
        showProfile();
    } catch (error) {
        loginResult.textContent = `Вход невозможен: ${error.message}`;
    }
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
    input.addEventListener("blur", async () => {
        user[paragraph.dataset.field] = input.value.trim();
        input.replaceWith(paragraph);
        showProfile();
        await request("PUT", "/api/profile", user);
    });
});

themeToggle.checked = localStorage.getItem("theme") === "dark";
themeToggle.addEventListener("change", () => {
    localStorage.setItem("theme", themeToggle.checked ? "dark" : "light");
});

loadGames();
