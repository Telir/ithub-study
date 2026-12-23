const API = location.port === "8000" ? "http://localhost:5000/api" : "/api";
const COVERS = ["box", "carcassonne", "catan", "chess", "codenames", "imaginarium", "jenga", "train", "uno"];

const find = selector => document.querySelector(selector);
const gameDialog = find("#game-dialog");
const formDialog = find("#form-dialog");
const loginDialog = find("#login-dialog");
const gameForm = find("#game-form");
const loginForm = find("#login-form");
const filters = find("#filters");

let user = null;
let editedGameId = null;
let isRegistration = false;
let afterLogin = null;

function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value;
    return element.innerHTML;
}

function formatDate(value) {
    return new Date(`${value}T00:00`).toLocaleDateString("ru-RU");
}

function today() {
    return new Date().toLocaleDateString("sv-SE");
}

function nextDay(value) {
    const date = new Date(`${value}T00:00`);
    date.setDate(date.getDate() + 1);
    return date.toLocaleDateString("sv-SE");
}

function showMessage(text) {
    const message = find("#message");
    message.textContent = text;
    message.classList.add("shown");
    clearTimeout(showMessage.timer);
    showMessage.timer = setTimeout(() => message.classList.remove("shown"), 3000);
}

async function request(method, path, body) {
    const headers = { "Content-Type": "application/json" };
    const token = localStorage.getItem("token");
    if (token) {
        headers.Authorization = token;
    }
    const response = await fetch(API + path, { method, headers, body: body && JSON.stringify(body) });
    const data = response.status === 204 ? null : await response.json();
    if (response.ok) {
        return data;
    }
    if (response.status === 401) {
        setUser(null);
    }
    throw new Error(data.error);
}

function setUser(newUser, token) {
    user = newUser;
    if (token) {
        localStorage.setItem("token", token);
    }
    if (!user) {
        localStorage.removeItem("token");
    }
    find("#login-button").textContent = user ? "Выйти" : "Войти";
}

function formatPlayers(game) {
    return game.min_players === game.max_players
        ? game.min_players
        : `${game.min_players}–${game.max_players}`;
}

function gameCard(game) {
    const isOwn = user !== null && game.owner_id === user.id;
    const status = game.busy_until
        ? `<span class="badge badge-busy">Занята до ${formatDate(game.busy_until)}</span>`
        : `<span class="badge">Свободна</span>`;
    const actions = isOwn
        ? `<button class="button button-light" data-open="${game.id}">Открыть</button>
           <button class="button" data-edit="${game.id}">Изменить</button>
           <button class="button button-light" data-delete="${game.id}">Удалить</button>`
        : `<button class="button" data-open="${game.id}">Взять в аренду</button>`;
    return `
        <article class="product-card">
            <img src="images/${escapeHtml(game.image)}" alt="Коробка игры «${escapeHtml(game.title)}»">
            <div class="product-body">
                ${status}
                <h3>${escapeHtml(game.title)}</h3>
                <p class="muted">${escapeHtml(game.category)}, игроков: ${formatPlayers(game)}, ${game.minutes} мин</p>
                <p class="muted">${game.rating ? `★ ${game.rating}, отзывов: ${game.reviews_count}` : "Отзывов пока нет"}</p>
                <p class="price">${game.price_per_day} ₽ за сутки</p>
                <div class="card-actions">${actions}</div>
            </div>
        </article>`;
}

async function loadGames() {
    const query = new URLSearchParams(new FormData(filters));
    const games = await request("GET", `/games?${query}`);
    find("#games").innerHTML = games.map(gameCard).join("")
        || `<p class="muted">Ничего не нашлось. Попробуйте изменить фильтры.</p>`;
}

async function loadOwnGames() {
    const games = await request("GET", `/games?owner=${user.id}`);
    find("#own-games").innerHTML = games.map(gameCard).join("")
        || `<p class="muted">Вы ещё не сдаёте игры. Добавьте первую.</p>`;
}

async function loadRentals() {
    const rentals = await request("GET", "/rentals");
    find("#rental-list").innerHTML = rentals.map(rental => `
        <article class="rental">
            <img src="images/${escapeHtml(rental.image)}" alt="">
            <div class="rental-info">
                <h3>${escapeHtml(rental.title)}</h3>
                <p>${formatDate(rental.start_date)} – ${formatDate(rental.end_date)}, ${rental.total_price} ₽</p>
                <p class="muted">Владелец: ${escapeHtml(rental.owner)}, ${escapeHtml(rental.city || "город не указан")}</p>
            </div>
            ${rental.status === "active"
                ? `<button class="button" data-return="${rental.id}">Вернуть</button>
                   <button class="button button-light" data-cancel="${rental.id}">Отменить</button>`
                : `<span class="badge">Возвращена</span>`}
        </article>`).join("") || `<p class="muted">Аренд пока нет.</p>`;
}

async function loadProfile() {
    const profile = await request("GET", "/profile");
    find("#profile-name").textContent = profile.name;
    for (const paragraph of document.querySelectorAll("[data-field]")) {
        paragraph.textContent = profile[paragraph.dataset.field];
    }
}

const views = {
    "catalog": loadGames,
    "my-games": loadOwnGames,
    "rentals": loadRentals,
    "profile": loadProfile,
};

async function showView() {
    let name = location.hash.slice(1);
    if (!views[name]) {
        name = "catalog";
    }
    if (name !== "catalog" && !user) {
        const target = location.hash;
        openLogin(() => location.hash = target);
        name = "catalog";
        history.replaceState(null, "", "#catalog");
    }
    for (const section of document.querySelectorAll(".view")) {
        section.hidden = section.id !== name;
    }
    for (const link of document.querySelectorAll(".nav a")) {
        link.classList.toggle("active", link.hash === `#${name}`);
    }
    await views[name]();
}

async function openGame(id) {
    const game = await request("GET", `/games/${id}`);
    const reviews = game.reviews.map(review => `
        <div class="review">
            <strong>${escapeHtml(review.author)}</strong> ${"★".repeat(review.rating)}
            <span class="muted">${formatDate(review.created_at)}</span>
            <p>${escapeHtml(review.text)}</p>
        </div>`).join("") || `<p class="muted">Отзывов пока нет.</p>`;
    const isOwn = user !== null && game.owner_id === user.id;
    const firstDay = game.busy_until ? nextDay(game.busy_until) : today();
    const rentalForm = isOwn ? `<p class="muted">Это ваша игра</p>` : `
                ${game.busy_until ? `<p class="badge badge-busy">Занята до ${formatDate(game.busy_until)}</p>` : ""}
                <form class="form" id="rental-form" data-game="${game.id}" data-price="${game.price_per_day}">
                    <div class="form-row">
                        <label>С какого дня <input type="date" name="start_date" min="${today()}" value="${firstDay}" required></label>
                        <label>По какой день <input type="date" name="end_date" min="${today()}" value="${firstDay}" required></label>
                    </div>
                    <p id="total"></p>
                    <p class="error" role="alert"></p>
                    <button class="button">Взять в аренду</button>
                </form>`;
    const reviewForm = isOwn ? "" : `
                <form class="form" id="review-form" data-game="${game.id}">
                    <label>Оценка
                        <select name="rating">
                            <option>5</option><option>4</option><option>3</option><option>2</option><option>1</option>
                        </select>
                    </label>
                    <label>Отзыв <textarea name="text" rows="2" maxlength="500" required></textarea></label>
                    <p class="error" role="alert"></p>
                    <div class="form-actions"><button class="button">Отправить отзыв</button></div>
                </form>`;
    gameDialog.innerHTML = `
        <div class="details">
            <img src="images/${escapeHtml(game.image)}" alt="Коробка игры «${escapeHtml(game.title)}»">
            <div>
                <h2 tabindex="-1" autofocus>${escapeHtml(game.title)}</h2>
                <p class="price">${game.price_per_day} ₽ за сутки
                    <span class="tooltip" tabindex="0">?<span class="tooltip-text">Платите владельцу при встрече, залог не нужен</span></span>
                </p>
                ${rentalForm}
            </div>
        </div>
        <div class="tabs">
            <input type="radio" name="tab" id="tab-about" checked>
            <label for="tab-about">Описание</label>
            <input type="radio" name="tab" id="tab-specs">
            <label for="tab-specs">Характеристики</label>
            <input type="radio" name="tab" id="tab-reviews">
            <label for="tab-reviews">Отзывы</label>
            <div class="tab-content content-about"><p>${escapeHtml(game.description)}</p></div>
            <div class="tab-content content-specs">
                <ul>
                    <li>Жанр: ${escapeHtml(game.category)}</li>
                    <li>Игроков: ${formatPlayers(game)}</li>
                    <li>Партия: ${game.minutes} минут</li>
                    <li>Владелец: ${escapeHtml(game.owner)}, ${escapeHtml(game.city || "город не указан")}</li>
                </ul>
            </div>
            <div class="tab-content content-reviews">
                ${reviews}
                ${reviewForm}
            </div>
        </div>
        <button class="button button-light dialog-close" type="button" data-close>Закрыть</button>`;
    if (!isOwn) {
        showTotal();
    }
    if (!gameDialog.open) {
        gameDialog.showModal();
    }
}

function showTotal() {
    const form = find("#rental-form");
    const days = (new Date(form.end_date.value) - new Date(form.start_date.value)) / 86400000 + 1;
    find("#total").textContent = days > 0 ? `Суток: ${days}, итого ${days * form.dataset.price} ₽` : "";
}

function setRegistration(value) {
    isRegistration = value;
    find("#login-title").textContent = isRegistration ? "Регистрация" : "Вход";
    find("#login-submit").textContent = isRegistration ? "Создать аккаунт" : "Войти";
    find("#login-switch").textContent = isRegistration ? "У меня есть аккаунт" : "Регистрация";
    find("#name-label").hidden = !isRegistration;
    find("#login-hint").hidden = isRegistration;
    loginForm.elements.name.disabled = !isRegistration;
    loginForm.querySelector(".error").textContent = "";
}

function openLogin(action = showView) {
    afterLogin = action;
    setRegistration(false);
    loginDialog.showModal();
}

function openGameForm(game) {
    editedGameId = game ? game.id : null;
    gameForm.reset();
    gameForm.querySelector(".error").textContent = "";
    find("#form-title").textContent = game ? "Изменить игру" : "Новая игра";
    if (game) {
        for (const field of ["title", "description", "category_id", "min_players", "max_players", "minutes", "price_per_day", "image"]) {
            gameForm.elements[field].value = game[field];
        }
    }
    formDialog.showModal();
}

function handleSubmit(form, action) {
    form.addEventListener("submit", async event => {
        event.preventDefault();
        const target = event.target;
        const error = target.querySelector(".error");
        error.textContent = "";
        try {
            await action(target, Object.fromEntries(new FormData(target)));
        } catch (problem) {
            error.textContent = problem.message;
        }
    });
}

handleSubmit(loginForm, async (form, data) => {
    const result = await request("POST", isRegistration ? "/register" : "/login", data);
    setUser(result.user, result.token);
    form.reset();
    loginDialog.close();
    showMessage(`Здравствуйте, ${user.name}!`);
    await loadGames();
    await afterLogin();
});

handleSubmit(gameForm, async (form, data) => {
    if (editedGameId) {
        await request("PUT", `/games/${editedGameId}`, data);
    } else {
        await request("POST", "/games", data);
    }
    formDialog.close();
    showMessage("Игра сохранена");
    await showView();
});

handleSubmit(gameDialog, async (form, data) => {
    if (!user) {
        openLogin(async () => {
            const game = await request("GET", `/games/${form.dataset.game}`);
            if (game.owner_id === user.id) {
                await openGame(game.id);
            }
        });
        return;
    }
    const gameId = Number(form.dataset.game);
    if (form.id === "review-form") {
        await request("POST", `/games/${gameId}/reviews`, data);
        await openGame(gameId);
        find("#tab-reviews").checked = true;
        showMessage("Отзыв сохранён");
    } else {
        const rental = await request("POST", "/rentals", { ...data, game_id: gameId });
        gameDialog.close();
        showMessage(`Игра забронирована, к оплате ${rental.total_price} ₽`);
        location.hash = "#rentals";
    }
    await loadGames();
});

const buttonActions = {
    open: id => openGame(id),
    edit: async id => openGameForm(await request("GET", `/games/${id}`)),
    delete: async id => {
        if (confirm("Удалить игру из проката?")) {
            await request("DELETE", `/games/${id}`);
            showMessage("Игра удалена");
            await showView();
        }
    },
    return: async id => {
        await request("PUT", `/rentals/${id}`);
        showMessage("Игра возвращена");
        await loadRentals();
    },
    cancel: async id => {
        await request("DELETE", `/rentals/${id}`);
        showMessage("Аренда отменена");
        await loadRentals();
    },
};

document.addEventListener("click", async event => {
    const button = event.target.closest("button");
    if (!button) {
        return;
    }
    if ("close" in button.dataset) {
        button.closest("dialog").close();
    }
    for (const [name, action] of Object.entries(buttonActions)) {
        if (button.dataset[name]) {
            try {
                await action(button.dataset[name]);
            } catch (problem) {
                showMessage(problem.message);
            }
        }
    }
});

find("#profile-fields").addEventListener("dblclick", event => {
    const paragraph = event.target.closest("[data-field]");
    if (!paragraph) {
        return;
    }
    const oldText = paragraph.textContent;
    const input = document.createElement("multiline" in paragraph.dataset ? "textarea" : "input");
    input.value = oldText;
    input.maxLength = "multiline" in paragraph.dataset ? 500 : 100;
    paragraph.replaceWith(input);
    input.focus();

    input.addEventListener("keydown", keyEvent => {
        if (keyEvent.key === "Enter" && !keyEvent.shiftKey) {
            keyEvent.preventDefault();
            input.blur();
        }
    });
    input.addEventListener("blur", async () => {
        const text = input.value.trim();
        paragraph.textContent = text;
        input.replaceWith(paragraph);
        if (text === oldText) {
            return;
        }
        try {
            await request("PUT", "/profile", { [paragraph.dataset.field]: text });
            showMessage("Профиль сохранён");
        } catch (problem) {
            paragraph.textContent = oldText;
            showMessage(problem.message);
        }
    });
});

gameDialog.addEventListener("input", event => {
    if (event.target.type === "date") {
        showTotal();
    }
});

find("#login-button").addEventListener("click", () => {
    if (user) {
        setUser(null);
        history.replaceState(null, "", "#catalog");
        showView();
    } else {
        openLogin();
    }
});

find("#login-switch").addEventListener("click", () => setRegistration(!isRegistration));

find("#add-game").addEventListener("click", () => openGameForm(null));
filters.addEventListener("submit", event => event.preventDefault());
filters.addEventListener("input", loadGames);
filters.addEventListener("reset", () => setTimeout(loadGames));
window.addEventListener("hashchange", showView);

const themeToggle = find("#theme-toggle");
themeToggle.checked = localStorage.getItem("theme") === "dark";
themeToggle.addEventListener("change", () => localStorage.setItem("theme", themeToggle.checked ? "dark" : "light"));

async function start() {
    find("#covers").insertAdjacentHTML("beforeend", COVERS.map((name, index) => `
        <label><input type="radio" name="image" value="${name}.svg" ${index ? "" : "checked"}><img src="images/${name}.svg" alt="${name}"></label>`).join(""));
    const categories = await request("GET", "/categories");
    const options = categories.map(category => `<option value="${category.id}">${escapeHtml(category.name)}</option>`).join("");
    filters.elements.category.insertAdjacentHTML("beforeend", options);
    gameForm.elements.category_id.innerHTML = options;
    if (localStorage.getItem("token")) {
        setUser(await request("GET", "/profile").catch(() => null));
    }
    await showView();
}

start().catch(() => showMessage("Сервер не отвечает. Запустите server.py"));
