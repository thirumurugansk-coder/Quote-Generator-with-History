const noteInput = document.getElementById("note-input");
const saveButton = document.getElementById("save-button");
const notesList = document.getElementById("notes-list");
const message = document.getElementById("message");
const noteCount = document.getElementById("note-count");
const charCount = document.getElementById("char-count");

function showMessage(text, isError = false) {
    message.textContent = text;
    message.classList.toggle("error", isError);
}

function formatDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Saved date unavailable";
    return date.toLocaleString(undefined, {
        day: "numeric", month: "short", year: "numeric",
        hour: "2-digit", minute: "2-digit"
    });
}

function renderNotes(notes) {
    noteCount.textContent = notes.length;
    notesList.replaceChildren();

    if (notes.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state panel";
        const icon = document.createElement("span");
        icon.className = "empty-icon";
        icon.textContent = "✧";
        const title = document.createElement("strong");
        title.textContent = "Nothing here just yet";
        const description = document.createElement("p");
        description.textContent = "Your saved notes will appear here. Write your first note to get started.";
        empty.append(icon, title, description);
        notesList.append(empty);
        return;
    }

    notes.forEach((note) => {
        const card = document.createElement("article");
        card.className = "note-card";

        const content = document.createElement("p");
        content.className = "note-text";
        content.textContent = note.text;

        const date = document.createElement("time");
        date.className = "note-date";
        date.dateTime = note.created_at;
        date.textContent = formatDate(note.created_at);

        card.append(content, date);
        notesList.append(card);
    });
}

async function loadNotes() {
    try {
        const response = await fetch("/notes");
        if (!response.ok) throw new Error("Could not load notes.");
        const notes = await response.json();
        renderNotes(notes);
    } catch (error) {
        notesList.textContent = "";
        const errorBox = document.createElement("div");
        errorBox.className = "empty-state panel";
        errorBox.textContent = error.message;
        notesList.append(errorBox);
    }
}

async function saveNote() {
    const text = noteInput.value.trim();

    // Friendly client-side check; the server independently validates every request.
    if (!text) {
        showMessage("Please write a note before saving.", true);
        noteInput.focus();
        return;
    }

    saveButton.disabled = true;
    showMessage("");

    try {
        const response = await fetch("/notes", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text })
        });
        const result = await response.json();

        if (!response.ok) throw new Error(result.error || "Unable to save note.");

        noteInput.value = "";
        updateCharacterCount();
        showMessage("Your note was saved successfully.");
        await loadNotes();
    } catch (error) {
        showMessage(error.message, true);
    } finally {
        saveButton.disabled = false;
    }
}

function updateCharacterCount() {
    charCount.textContent = `${noteInput.value.length} / 5000`;
}

saveButton.addEventListener("click", saveNote);
noteInput.addEventListener("input", updateCharacterCount);
noteInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") saveNote();
});

updateCharacterCount();
loadNotes();
