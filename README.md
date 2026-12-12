# ⚡ AutoMateX Pro — Python Workflow Automation Suite

**AutoMateX Pro** is a modern, light-mode desktop automation suite built with Python and Tkinter for **Task 3 of the CodeAlpha Python Programming Internship**. It brings together three practical real-world workflow automation tools—a **`.JPG` Image Organizer**, a **Regex Email Address Extractor**, and a **Multi-URL Webpage `<title>` Scraper**—wrapped inside a multi-user desktop app with authentication, circular photo avatars, persistent lifetime statistics, and a live execution console.

---

## ✨ Key Features

### 🔐 1. Multi-User Authentication & Profile System
* **Split-Screen Auth UI:** Clean sign-in and account registration interface with password visibility toggle (`Show` / `Hide`).
* **SHA-256 Credential Security:** Passwords are hashed using Python's built-in `hashlib` before local persistence.
* **Custom Circular Avatar System:** Upload `.png`, `.jpg`, `.jpeg`, `.webp`, or `.bmp` profile photos with automatic EXIF rotation correction (`ImageOps.exif_transpose`), 4x supersampled anti-aliased circular masking, `↻ Rotate` (90° clockwise), and `Remove` controls.
* **Persistent User Profiles (`automatex_users.json`):** Stores each user's profile info, avatar path, and lifetime automation metrics across sessions.
* **Built-in Demo Account:** Pre-configured `demo` / `1234` credentials for instant testing and video walkthroughs.

### 📁 2. Smart `.JPG` / `.JPEG` File Organizer (`os` & `shutil`)
* **Automated Directory Scanning:** Scans any messy source folder for `.jpg` and `.jpeg` images (case-insensitive) while leaving non-image files untouched.
* **Safe Collision Handling:** Automatically renames duplicate files in the destination directory (`photo_1.jpg`, `photo_2.jpg`) so existing files are never overwritten.
* **Preview & One-Click Sample Generator:** Includes a `🔍 Preview .JPG Files` scanner and a `✨ Create Sample Test Folder` generator for instant sandbox testing.

### 📧 3. Regex Email Address Extractor (`re` & File I/O)
* **Pattern Matching & Deduplication:** Extracts valid email addresses from raw pasted text or imported `.txt`, `.log`, `.csv`, and `.md` files while preserving order and removing case-insensitive duplicates.
* **Structured Export:** Save extracted email lists directly as clean `.txt` lists or numbered `.csv` spreadsheets.

### 🌐 4. Multi-URL Webpage Title Scraper (`urllib`, `re` & `html`)
* **Asynchronous Background Execution:** Fetches live HTML headers for single or comma-separated URLs in a background `threading.Thread` so the GUI stays responsive.
* **HTML Entity Decoding:** Extracts `<title>` tags and unescapes HTML entities cleanly into a structured table.
* **Timestamped Report Export:** Export scraped URLs, titles, and HTTP fetch statuses to a formatted `.txt` report.

### 📊 5. Live KPI Tracking & Activity Console
* **3 Real-Time KPI Cards:** Tracks **JPG Files Organized**, **Emails Extracted**, and **Webpages Scraped** per user.
* **Live Automation Log:** Timestamped execution console logging every file move, regex scan, and web request in real time.

---

## 🛠️ Tech Stack & Libraries Used

| Category | Technology / Module | Purpose |
| :--- | :--- | :--- |
| **Core Language** | Python 3.10+ | Automation logic, regex parsing, and file operations |
| **Desktop GUI** | `tkinter` & `ttk` | Light-mode tabbed workspace, tables, and file dialogs |
| **File Automation** | `os`, `shutil`, `pathlib` | Directory traversal, folder creation, and safe file moving |
| **Text & Web Parsing** | `re`, `urllib.request`, `html` | Email pattern extraction and webpage `<title>` scraping |
| **Concurrency** | `threading` | Non-blocking background HTTP requests for web scraping |
| **Image Processing** | `Pillow` (`PIL`) | EXIF auto-orientation, circular avatar cropping, rotation |
| **Persistence & Export** | `json`, `hashlib`, `csv`, `datetime` | Local user database, SHA-256 hashing, and `.csv`/`.txt` exports |

---

## 🏗️ System Architecture

```text
+-----------------------------------------------------------------------+
|                       1. AUTHENTICATION LAYER                         |
|   • Split-Screen Sign In / Sign Up UI                                 |
|   • SHA-256 Credential Verification & Session State                   |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|                    2. AUTOMATION ENGINE (3 MODULES)                   |
|   • Module 1 (os + shutil): Scan dir -> Filter .jpg/.jpeg -> Move     |
|   • Module 2 (re + File I/O): Regex match -> Deduplicate -> Export    |
|   • Module 3 (urllib + Threading): Async HTTP GET -> Parse <title>    |
+-----------------------------------+-----------------------------------+
                                    |
                    +---------------+---------------+
                    v                               v
+-----------------------------------+   +-------------------------------+
|      3. PRESENTATION LAYER        |   |   4. PERSISTENCE & LOGGING    |
|   • 3 Live KPI Metric Cards       |   |   • automatex_users.json      |
|   • Segmented Module Switcher     |   |   • avatars/<user>_avatar.png |
|   • Circular Avatar & Profile UI  |   |   • Live Timestamped Console  |
+-----------------------------------+   +-------------------------------+
```

---

## 📁 Project Structure

```text
CodeAlpha_TaskAutomation/
├── automation_suite_gui.pyw   # Main Light-Mode Desktop Automation Suite
├── automatex_users.json       # Auto-generated user profiles & lifetime stats
├── avatars/                   # Auto-generated directory storing user avatars
└── README.md                  # Project documentation
```

---

## 🚀 Getting Started

### 1. Prerequisites
Ensure **Python 3.10 or higher** is installed on your machine.

### 2. Clone the Repository
```bash
git clone https://github.com/<your-username>/CodeAlpha_TaskAutomation.git
cd CodeAlpha_TaskAutomation
```

### 3. Install Optional Dependency (For Circular Profile Picture Cropping)
```bash
pip install pillow
```
> *Note: If `Pillow` is not installed, the application still runs normally and renders circular user-initial badges.*

### 4. Run the Application
```bash
python automation_suite_gui.pyw
```

---

## 📖 Quick Usage Guide

1. **Sign In:** Log in using the built-in demo account (`Username: demo`, `Password: 1234`) or click **Create an account** to register a new profile.
2. **Customize Profile:** Click **My Profile** (or your top-right avatar) to upload a profile picture, rotate/remove it, or update your display name and bio.
3. **Organize `.JPG` Files:** Open **1. JPG Image Organizer**, click **✨ Create Sample Test Folder** (or browse any folder), and click **🚀 Move All .JPG Files Now**.
4. **Extract Emails:** Switch to **2. Email Address Extractor**, load a `.txt` file or sample text, click **⚡ Extract Unique Emails**, and save as `.txt` or `.csv`.
5. **Scrape Webpage Titles:** Open **3. Webpage Title Scraper**, enter one or more comma-separated URLs, click **🌐 Fetch & Scrape Title**, and export the `.txt` report.

---

## 🎓 Internship Acknowledgment

Developed as part of the **CodeAlpha Python Programming Internship** (Task 3: *Task Automation with Python Scripts*).

* **Repository:** `CodeAlpha_TaskAutomation`
* **Organization:** [@CodeAlpha](https://www.codealpha.tech)

---

## 📝 License

This project is open-source and available under the [MIT License](LICENSE).