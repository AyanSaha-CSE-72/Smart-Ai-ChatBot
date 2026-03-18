import os
import queue
import re
import threading
import time
import tkinter
from tkinter import *
from tkinter import filedialog
from tkinter import messagebox
from tkinter import scrolledtext

import google.generativeai as genai

# Initializing a queue to maintain responses from the worker thread.
response_queue = queue.Queue()
conversation_history = []
last_assistant_message = ""
PLACEHOLDER_TEXT = "Ask anything. Press Enter to send, Shift+Enter for a new line."

THEME = {
    "app_bg": "#0f172a",
    "panel": "#1e293b",
    "panel_soft": "#334155",
    "card": "#f8fafc",
    "ink": "#0f172a",
    "accent": "#f97316",
    "accent_hover": "#ea580c",
    "muted": "#94a3b8",
    "user": "#38bdf8",
    "bot": "#2dd4bf",
    "danger": "#f43f5e",
    "glass": "#1e293b",
}

COLORS = [
    "#f43f5e", "#8b5cf6", "#06b6d4", "#10b981", "#f59e0b", "#d946ef", "#6366f1"
]

# Configure Google Generative AI
API_KEY = os.getenv("GEMINI_API_KEY", "Update with your actual API key").strip()
genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.0-flash")
chat = model.start_chat()


def format_api_error(error):
    """Return a short, user-friendly error message for Gemini API failures."""
    message = str(error)
    lowered = message.lower()

    if "api_key_invalid" in lowered or "api key not valid" in lowered:
        return (
            "Invalid Gemini API key. Set a valid key in environment variable GEMINI_API_KEY "
            "or replace the placeholder key in this file."
        )

    if "quota exceeded" in lowered or "429" in lowered:
        retry_match = re.search(r"Please retry in\s*([\d.]+)s", message, re.IGNORECASE)
        retry_hint = ""
        if retry_match:
            retry_hint = f" Retry in about {retry_match.group(1)}s."

        return (
            "Gemini API quota exceeded. Check Google AI Studio billing/quota for this key "
            "or use a different key/model." + retry_hint
        )

    return message.splitlines()[0] if message else "Unknown API error"


def has_configured_api_key():
    """Basic guard to catch placeholders before making API calls."""
    if not API_KEY:
        return False
    if API_KEY.lower() == "your api key":
        return False
    if not API_KEY.startswith("AIza"):
        return False
    return True


def send_message_async(text):
    """Send message to Gemini API in a separate thread."""
    try:
        if not has_configured_api_key():
            response_queue.put(
                (
                    "error",
                    "Gemini API key is missing or invalid. Add a valid key to GEMINI_API_KEY and restart the app.",
                )
            )
            return

        response = chat.send_message(text)
        response_queue.put(("success", response.text.strip() or "No response returned."))
    except Exception as error:
        response_queue.put(("error", format_api_error(error)))


def append_message(role, text):
    """Render message with headers for better chat readability."""
    global last_assistant_message
    stamp = time.strftime("%H:%M")
    displayText.configure(state=NORMAL)

    if role in ("user", "bot", "error"):
        history_role = "assistant" if role in ("bot", "error") else "user"
        conversation_history.append({"role": history_role, "time": stamp, "text": text})

    if role == "bot":
        last_assistant_message = text

    if role == "user":
        displayText.insert(END, f"You  {stamp}\n", "user_header")
        displayText.insert(END, text + "\n\n", "user_body")
    elif role == "error":
        displayText.insert(END, f"Assistant  {stamp}\n", "bot_header")
        displayText.insert(END, text + "\n\n", "error_body")
    else:
        displayText.insert(END, f"Assistant  {stamp}\n", "bot_header")
        displayText.insert(END, text + "\n\n", "bot_body")

    displayText.see(END)
    displayText.configure(state=DISABLED)


def show_typing_indicator(show=True):
    typing_line = "Assistant is thinking...\n"
    displayText.configure(state=NORMAL)
    if show:
        displayText.insert(END, typing_line, "typing")
    else:
        start = displayText.search(typing_line, "1.0", END)
        if start:
            finish = f"{start}+{len(typing_line)}c"
            displayText.delete(start, finish)
    displayText.see(END)
    displayText.configure(state=DISABLED)


def set_busy_state(is_busy):
    send.configure(state=DISABLED if is_busy else NORMAL)
    inputText.configure(state=DISABLED if is_busy else NORMAL)
    status_label.configure(
        text="Assistant is typing..." if is_busy else "Ready",
        fg=THEME["accent"] if is_busy else THEME["muted"],
    )
    if not is_busy:
        inputText.focus_set()


def get_user_text():
    if is_placeholder_active():
        return ""
    return inputText.get("1.0", END).strip()


def clear_input():
    inputText.delete("1.0", END)


def is_placeholder_active():
    current = inputText.get("1.0", END).strip()
    return current == PLACEHOLDER_TEXT


def activate_placeholder():
    if inputText.get("1.0", END).strip():
        return
    inputText.insert("1.0", PLACEHOLDER_TEXT)
    inputText.configure(fg=THEME["muted"])


def remove_placeholder():
    if is_placeholder_active():
        inputText.delete("1.0", END)
        inputText.configure(fg="white")


def OnClick(event=None):
    """Handle Send button click, Enter key, or Ctrl+Enter."""
    text = get_user_text()
    if not text:
        return "break"

    clear_input()
    append_message("user", text)
    set_busy_state(True)
    show_typing_indicator(True)

    threading.Thread(target=send_message_async, args=(text,), daemon=True).start()
    root.after(120, check_queue)
    return "break"


def handle_enter(event):
    """Send on Enter, allow Shift+Enter for a new line."""
    if event.state & 0x0001:
        return None
    return OnClick(event)


def check_queue():
    """Check queue for API response and update UI."""
    try:
        status, result = response_queue.get_nowait()
        show_typing_indicator(False)
        append_message("bot" if status == "success" else "error", result)
        set_busy_state(False)
        activate_placeholder()
    except queue.Empty:
        root.after(120, check_queue)


def seed_prompt(prompt_text):
    """Quick prompt buttons to help users start conversations faster."""
    remove_placeholder()
    clear_input()
    inputText.insert("1.0", prompt_text)
    inputText.focus_set()


def build_transcript_text():
    """Create plain-text transcript from chat history."""
    if not conversation_history:
        return "No conversation found."

    chunks = []
    for item in conversation_history:
        name = "You" if item["role"] == "user" else "Assistant"
        chunks.append(f"{name} [{item['time']}]\n{item['text']}")
    return "\n\n".join(chunks)


def save_chat_transcript():
    """Save conversation history to a .txt file."""
    if not conversation_history:
        messagebox.showinfo("Save Chat", "No conversation to save yet.")
        return

    suggested_name = f"chat_transcript_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    output_path = filedialog.asksaveasfilename(
        title="Save Chat Transcript",
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt")],
        initialfile=suggested_name,
    )
    if not output_path:
        return

    try:
        with open(output_path, "w", encoding="utf-8") as file:
            file.write(build_transcript_text())
        status_label.configure(text="Chat saved", fg=THEME["bot"])
    except OSError as error:
        messagebox.showerror("Save Failed", f"Could not save file.\n{error}")


def copy_last_response():
    """Copy the latest assistant response to clipboard."""
    if not last_assistant_message:
        messagebox.showinfo("Copy Reply", "No assistant reply available to copy.")
        return

    root.clipboard_clear()
    root.clipboard_append(last_assistant_message)
    status_label.configure(text="Last reply copied", fg=THEME["bot"])


def clear_chat(reset_session=True):
    """Clear visible chat and optionally reset Gemini session history."""
    global chat
    global last_assistant_message

    if reset_session:
        chat = model.start_chat()

    conversation_history.clear()
    last_assistant_message = ""
    displayText.configure(state=NORMAL)
    displayText.delete("1.0", END)
    displayText.configure(state=DISABLED)
    clear_input()
    activate_placeholder()
    status_label.configure(text="Ready", fg=THEME["muted"])


def go_to_chat():
    page2.tkraise()
    inputText.focus_set()


def NewChat():
    """Reset chat on clicking New Chat and return to the welcome screen."""
    clear_chat(reset_session=True)
    page1.tkraise()


# Setting the root window
root = tkinter.Tk()
root.geometry("1160x760")
root.minsize(980, 620)
root.title("Smart ChatBot")
root.configure(bg=THEME["app_bg"])

# Adding multiple frames
page1 = Frame(root, bg=THEME["app_bg"])
page2 = Frame(root, bg=THEME["app_bg"])

# Showing one page at a time
for page in (page1, page2):
    page.place(relx=0, rely=0, relwidth=1, relheight=1)

# Welcome page
welcome_card = Frame(page1, bg=THEME["panel"], highlightthickness=2, highlightbackground="#334155")
welcome_card.pack(expand=True, padx=80, pady=60, fill=BOTH)

front = Label(
    welcome_card,
    text="ChatBot Studio",
    font=("Trebuchet MS", 44, "bold"),
    bg=THEME["panel"],
    fg=THEME["card"],
)
front.pack(anchor="center", pady=(70, 8))

subtitle = Label(
    welcome_card,
    text="Your fast AI assistant for ideas, writing, coding, and daily tasks.",
    font=("Trebuchet MS", 15),
    bg=THEME["panel"],
    fg=THEME["muted"],
)
subtitle.pack(anchor="center", pady=(0, 24))

feature_bar = Frame(welcome_card, bg=THEME["panel"])
feature_bar.pack(anchor="center", pady=14)

for text in ("Instant answers", "Clean interface", "Context memory"):
    badge = Label(
        feature_bar,
        text=text,
        font=("Segoe UI", 10, "bold"),
        bg=THEME["panel_soft"],
        fg=THEME["card"],
        padx=14,
        pady=8,
    )
    badge.pack(side=LEFT, padx=8)

start = Button(
    welcome_card,
    text="Launch Chat",
    command=go_to_chat,
    font=("Segoe UI", 13, "bold"),
    bg=THEME["accent"],
    fg="white",
    activebackground=THEME["accent_hover"],
    activeforeground="white",
    relief=FLAT,
    cursor="hand2",
    padx=24,
    pady=10,
)
start.pack(anchor="center", pady=(30, 70))

# Chat page header
header = Frame(page2, bg=THEME["panel"], pady=12, padx=14)
header.pack(fill=X, padx=16, pady=(14, 6))

back = Button(
    header,
    text="New Chat",
    command=NewChat,
    bg=THEME["panel_soft"],
    fg=THEME["card"],
    activebackground="#334155",
    activeforeground="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    cursor="hand2",
    padx=12,
    pady=6,
)
back.pack(side=LEFT)

name = Label(
    header,
    text="Smart ChatBot",
    font=("Trebuchet MS", 24, "bold"),
    bg=THEME["panel"],
    fg=THEME["card"],
)
name.pack(side=LEFT, padx=20)

status_label = Label(
    header,
    text="Ready",
    font=("Segoe UI", 10, "bold"),
    bg=THEME["panel"],
    fg=THEME["muted"],
)
status_label.pack(side=RIGHT, padx=8)

# Suggestion chips
suggestions_title = Label(
    page2,
    text="Suggestions",
    font=("Segoe UI", 10, "bold"),
    bg=THEME["app_bg"],
    fg=THEME["accent"],
)
suggestions_title.pack(anchor="w", padx=16, pady=(10, 0))

suggestions = Frame(page2, bg=THEME["app_bg"])
suggestions.pack(fill=X, padx=16, pady=(2, 10))

for i, chip_text in enumerate([
    "🎨 UI/UX Design Ideas",
    "💻 Debug my code",
    "🚀 Startup Pitch",
    "📝 Write Blog Post",
]):
    chip_color = COLORS[i % len(COLORS)]
    chip = Button(
        suggestions,
        text=chip_text,
        command=lambda value=chip_text: seed_prompt(value),
        bg=THEME["panel_soft"],
        fg=chip_color,
        activebackground=chip_color,
        activeforeground="white",
        relief=FLAT,
        font=("Segoe UI", 9, "bold"),
        cursor="hand2",
        padx=12,
        pady=6,
        highlightthickness=1,
        highlightbackground=chip_color
    )
    chip.pack(side=LEFT, padx=(0, 8), pady=4)

# Action buttons
actions = Frame(page2, bg=THEME["app_bg"])
actions.pack(fill=X, padx=16, pady=(0, 4))

copy_btn = Button(
    actions,
    text="Copy Last Reply",
    command=copy_last_response,
    bg=THEME["panel_soft"],
    fg=THEME["card"],
    activebackground="#334155",
    activeforeground="white",
    relief=FLAT,
    font=("Segoe UI", 9, "bold"),
    cursor="hand2",
    padx=10,
    pady=5,
)
copy_btn.pack(side=LEFT, padx=(0, 8))

save_btn = Button(
    actions,
    text="Save Chat",
    command=save_chat_transcript,
    bg=THEME["panel_soft"],
    fg=THEME["card"],
    activebackground="#334155",
    activeforeground="white",
    relief=FLAT,
    font=("Segoe UI", 9, "bold"),
    cursor="hand2",
    padx=10,
    pady=5,
)
save_btn.pack(side=LEFT, padx=(0, 8))

clear_btn = Button(
    actions,
    text="Clear Chat",
    command=lambda: clear_chat(reset_session=True),
    bg=THEME["panel_soft"],
    fg=THEME["card"],
    activebackground="#334155",
    activeforeground="white",
    relief=FLAT,
    font=("Segoe UI", 9, "bold"),
    cursor="hand2",
    padx=10,
    pady=5,
)
clear_btn.pack(side=LEFT)

# Chat history area
chat_card = Frame(page2, bg=THEME["panel_soft"], padx=2, pady=2)
chat_card.pack(fill=BOTH, expand=True, padx=16, pady=8)

displayText = scrolledtext.ScrolledText(
    chat_card,
    wrap=tkinter.WORD,
    height=18,
    state=DISABLED,
    bg=THEME["panel"],
    fg=THEME["card"],
    font=("Segoe UI", 11),
    relief=FLAT,
    padx=14,
    pady=12,
    insertbackground="white",
)
displayText.pack(fill=BOTH, expand=True)

displayText.tag_config("user_header", foreground=THEME["user"], font=("Segoe UI", 10, "bold"))
displayText.tag_config("bot_header", foreground=THEME["bot"], font=("Segoe UI", 10, "bold"))
displayText.tag_config("user_body", foreground=THEME["card"], spacing3=10)
displayText.tag_config("bot_body", foreground=THEME["card"], spacing3=10)
displayText.tag_config("error_body", foreground=THEME["danger"], spacing3=10)
displayText.tag_config("typing", foreground=THEME["muted"], font=("Segoe UI", 10, "italic"))

# Composer area
composer = Frame(page2, bg=THEME["app_bg"])
composer.pack(fill=X, padx=16, pady=(0, 16))

input_label = Label(
    composer,
    text="Message",
    font=("Segoe UI", 10, "bold"),
    bg=THEME["app_bg"],
    fg=THEME["muted"],
)
input_label.pack(anchor="w", pady=(2, 4))

composer_row = Frame(composer, bg=THEME["app_bg"])
composer_row.pack(fill=X)

inputText = scrolledtext.ScrolledText(
    composer_row,
    wrap=tkinter.WORD,
    height=4,
    bg=THEME["panel_soft"],
    fg="white",
    font=("Segoe UI", 11),
    relief=FLAT,
    padx=12,
    pady=10,
    insertbackground="white",
    highlightthickness=1,
    highlightbackground="#475569",
)
inputText.pack(side=LEFT, fill=BOTH, expand=True)
inputText.focus_set()

send = Button(
    composer_row,
    text="Send",
    command=OnClick,
    bg=THEME["accent"],
    fg="white",
    activebackground=THEME["accent_hover"],
    activeforeground="white",
    font=("Segoe UI", 11, "bold"),
    relief=FLAT,
    cursor="hand2",
    padx=16,
    pady=12,
)
send.pack(side=LEFT, padx=(10, 0), anchor="n")

hint = Label(
    composer,
    text="Enter: send    Shift+Enter: new line",
    font=("Segoe UI", 9),
    bg=THEME["app_bg"],
    fg=THEME["muted"],
)
hint.pack(anchor="w", pady=(5, 0))

# Input bindings
inputText.bind("<Return>", handle_enter)
inputText.bind("<Control-Return>", OnClick)
inputText.bind("<FocusIn>", lambda _: remove_placeholder())
inputText.bind("<FocusOut>", lambda _: activate_placeholder())

activate_placeholder()

# Ensuring the first page opens always
page1.tkraise()

root.mainloop()
