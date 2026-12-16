const $ = id => document.getElementById(id);

function safe(value) {
    const el = document.createElement("div");
    el.textContent = String(value ?? "");
    return el.innerHTML;
}

async function api(url, data) {
    const response = await fetch(url, data === undefined ? {} : {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(data)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Please try again.");
    return result;
}

function show(id) {
    document.querySelectorAll("main section").forEach(section => {
        section.hidden = section.id !== id;
    });
    if (id === "boards") loadBoards();
    if (id === "identity") loadBrand();
}

function renderAssets(assets) {
    $("assets").innerHTML = assets.length ? assets.map(asset => `
        <article>
            <div class="asset-icon">${
                asset.mime_type.startsWith("image") ? "✿" :
                asset.mime_type.startsWith("audio") ? "♫" : "▤"
            }</div>
            <h3>${safe(asset.filename)}</h3>
            <span class="status ${safe(asset.status)}">${safe(asset.status)}</span>
            <p>${safe(asset.summary || asset.error || "Waiting for analysis...")}</p>
            <small>${safe((asset.tags || []).join(" · "))}</small>
        </article>
    `).join("") : "<p>A little empty here. Let's create something.</p>";
}

let searching = false;

async function loadAssets(reset = true) {
    if (reset) searching = false;
    const assets = await api("/assets");
    $("total").textContent = assets.length;
    $("completed").textContent = assets.filter(a => a.status === "Completed").length;
    $("pending").textContent = assets.filter(a =>
        ["Pending", "Processing"].includes(a.status)).length;

    if (!searching) renderAssets(assets);
    return assets;
}

async function upload() {
    const file = $("file").files[0];
    if (!file) {
        $("message").textContent = "Choose a file first.";
        return;
    }

    const form = new FormData();
    form.append("file", file);
    $("message").textContent = "Uploading your inspiration...";

    try {
        const response = await fetch("/upload", {
            method: "POST", body: form
        });
        const result = await response.json();
        $("message").textContent = result.message || result.error;
        await loadAssets();
    } catch {
        $("message").textContent = "Upload failed. Please try again.";
    }
}

async function searchAssets() {
    try {
        searching = true;
        renderAssets(await api("/search", {query: $("query").value}));
    } catch (error) {
        alert(error.message);
    }
}

async function loadBoards() {
    const boards = await api("/collections");
    const assets = await loadAssets(false);

    $("boardList").innerHTML = boards.map(board => `
        <article>
            <h3>♡ ${safe(board.name)}</h3>
            <p>${safe(board.assets.join(", ") || "No assets yet")}</p>
        </article>
    `).join("");

    $("boardSelect").innerHTML = boards.map(board =>
        `<option value="${board.id}">${safe(board.name)}</option>`
    ).join("");

    $("assetSelect").innerHTML = assets.map(asset =>
        `<option value="${safe(asset.id)}">${safe(asset.filename)}</option>`
    ).join("");
}

async function createBoard() {
    try {
        await api("/collections", {name: $("boardName").value});
        $("boardName").value = "";
        await loadBoards();
    } catch (error) { alert(error.message); }
}

async function addToBoard() {
    if (!$("boardSelect").value || !$("assetSelect").value) {
        alert("Create a moodboard and upload an asset first.");
        return;
    }

    await api("/collections/add", {
        collection_id: Number($("boardSelect").value),
        asset_id: $("assetSelect").value
    });
    await loadBoards();
}

async function generateCaption() {
    $("captionResult").textContent = "Finding the right words...";
    try {
        const result = await api("/captions", {
            idea: $("idea").value,
            tone: $("tone").value
        });
        $("captionResult").textContent =
            result.caption + "\n\n" + result.mode;
    } catch (error) {
        $("captionResult").textContent = error.message;
    }
}

async function saveBrand() {
    await api("/brand-kit", {
        name: $("brandName").value,
        tone: $("brandTone").value,
        audience: $("audience").value,
        colors: $("colors").value
    });
    $("brandMessage").textContent = "Your brand kit is saved ♡";
}

async function loadBrand() {
    const brand = await api("/brand-kit");
    $("brandName").value = brand.name || "";
    $("brandTone").value = brand.tone || "";
    $("audience").value = brand.audience || "";
    $("colors").value = brand.colors || "";
}

loadAssets();
setInterval(() => loadAssets(false).catch(console.error), 3000);
