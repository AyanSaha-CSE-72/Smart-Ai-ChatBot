# Smart Ai ChatBot

A desktop AI chatbot built with Python and Tkinter, powered by Google Gemini (`gemini-2.0-flash`).

## Overview

Smart ChatBot is a modern two-page desktop app:

- Welcome screen with quick launch
- Chat workspace with:
  - Prompt suggestion chips
  - Enter to send, Shift+Enter for new line
  - Async API requests (UI stays responsive)
  - Typing indicator and status updates
  - Copy last assistant reply
  - Save chat transcript as `.txt`
  - Clear/reset chat session

## Project Structure

```text
Smart Ai ChatBot/
├── README.md
└── Smart ChatBot/
    ├── chatBot.py
    └── __pycache__/
```

## Tech Stack

- Python 3.9+
- Tkinter (GUI)
- `google-generativeai` (Gemini API client)
- Standard libraries: `threading`, `queue`, `time`, `os`, `re`

## Features

- Beautiful modern Tkinter interface with custom theme colors
- Separate worker thread for Gemini requests
- Queue-based main-thread UI update pattern
- Basic API key validation before sending requests
- Friendly error handling for:
  - Invalid API key
  - Quota/rate-limit scenarios
- Conversation history tracking with timestamps
- Export full conversation transcript

## Requirements

Install dependency:

```bash
pip install google-generativeai
```

> Tkinter is usually included with standard Python installations.

## How to Use

1. Launch app and click **Launch Chat**.
2. Type your message (or click a suggestion chip).
3. Press **Enter** to send.
4. Use:
   - **Copy Last Reply** to copy latest assistant output
   - **Save Chat** to export transcript
   - **Clear Chat** to reset conversation and start fresh

## Error Handling Notes

The app returns clearer messages when:

- API key is missing or invalid
- Gemini quota is exceeded

If you see key-related errors:

- Verify `GEMINI_API_KEY` is set correctly
- Restart terminal/editor after setting environment variables

## Security Note

Do not hardcode API keys in source files for public repositories. Prefer environment variables and secret management.

## Potential Improvements

- Add model selector in UI
- Add markdown rendering in chat window
- Add persistent local chat history (JSON/SQLite)
- Add unit tests for helper functions
- Add packaging (`.exe`) for easier Windows distribution

## 👨‍💻 Author

Ayan Saha  
BSc in Computer Science and Engineering  
National Institute of Textile Engineering and Research (NITER)

## ⭐ Support the Project

If you find this project helpful, please consider giving it a star ⭐ on GitHub.
