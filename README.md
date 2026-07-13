# 🌐 browse_me

[![PyQt6](https://img.shields.io/badge/Framework-PyQt6-blue.svg?style=flat-edge&logo=qt)](https://www.qt.io/)
[![Python](https://img.shields.io/badge/Language-Python%203.10%2B-darkgreen.svg?style=flat-edge&logo=python)](https://www.python.org/)
[![AdBlock](https://img.shields.io/badge/AdBlock-Built--in-red.svg?style=flat-edge)](https://github.com/)
[![License](https://img.shields.io/badge/License-MIT-purple.svg?style=flat-edge)](https://opensource.org/licenses/MIT)

Welcome to **browse_me**, a sleek, lightweight, and modern web browser built from the ground up using **Python** and **PyQt6 (Qt WebEngine)**. By combining the safety and simplicity of Python with the raw power of Chromium's rendering engine, `browse_me` provides a fast, privacy-focused, and highly customizable surfing experience.

Designed with a clean, **Firefox-inspired aesthetic**, `browse_me` features built-in host-level ad-blocking, an automated YouTube ad-skipping engine, a built-in multi-level bookmark organizer, chronological history tracking, local password storage, and an entirely isolated **🕵️ Incognito Mode** to browse the web with zero trace.

---

## 🎨 Interactive User Interface Mockup

Below is a conceptual layout of the browser's interface, showing its clean structure, Firefox-style address bar, and dynamic tab management:

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│  🌐 browse_me                                                                   _  □  × │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ [ Home ] [ Github ] [ YouTube ] [ + ]                                     ⭐  📚  ☰   │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ ◄  ►  ⟳  ⌂  [ https://github.com/_____________________________ ]  🌍 Translate  🛡️ AdBlock│
├────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│  ┌──────────────────────────────────────────────────────────────────────────────────┐  │
│  │                                                                                  │  │
│  │                              GitHub - Where the world builds...                  │  │
│  │                                                                                  │  │
│  │                              [ Sign Up ]       [ Explore ]                       │  │
│  │                                                                                  │  │
│  │                                                                                  │  │
│  │                                                                                  │  │
│  │                                                                                  │  │
│  │                                                                                  │  │
│  │                                                                                  │  │
│  └──────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                        │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ Ready                                                                                  │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## ✨ Core Features

### 🛡️ Built-In Privacy & Ad-Blocking
*   **Host-Based AdBlocker**: Equipped with a custom `QWebEngineUrlRequestInterceptor` that actively blocks request requests from known advertising and telemetry servers (such as DoubleClick, Taboola, Outbrain, and Google AdServices). Toggleable with a single click from the main toolbar!
*   **YouTube Video Ad Skipper**: Injects an active, lightweight JavaScript observer directly into the main page world to instantly detect and press video skip buttons, fast-forward through ad streams, and hide intrusive banner overlays seamlessly.

### 🕵️ State-Isolated Incognito Mode
*   **Complete Isolation**: Spawns a dedicated, fully decoupled window utilizing an in-memory `QWebEngineProfile` that never touches your persistent cookies, local databases, settings, or search history. Once the incognito window is closed, all traces are flushed instantly.

### 📚 Power-User Browsing Management
*   **Tree-Structured Bookmark Manager**: Create folders, organize items, and easily drag and drop your bookmarks inside an intuitive nested tree manager.
*   **Chronological History categorization**: Browse-history is sorted automatically into user-friendly timeframes—*Today, Yesterday, This Week, This Month, and Older*—giving you quick, searchable access to your past journeys.
*   **Local Password Manager**: A secure, table-based local organizer to store, edit, delete, and manage credentials with complete control. Saved details are stored inside a local `passwords.json` file.
*   **Firefox-Style Smart Address Bar**: A beautiful custom QLineEdit that autocompletes single domains (e.g. typing `github` becomes `https://github.com) and instantly routes multi-word phrases directly into Google search queries. Selecting text automatically moves focus backwards to keep long URLs left-scrolled and readable.
*   **Dynamic Tab Management**: Easily drag, re-order, and close tabs. A special async "+" tab stays securely locked at the far right of your tab list, enabling rapid single-click tab additions without race conditions.

### 🔧 Developer & Utility Integration
*   **Chromium Developer Tools**: Launch a full debugger console inside a browser tab to inspect elements, monitor console logs, and analyze network requests on port 9222.
*   **Smart Translations**: Instantly translate the current web page to English via a secure, automatic Google Translate pipeline.
*   **Fluid HTML5 Fullscreen Support**: Enjoy theater modes and full-screen video players on YouTube and Netflix with instant restoration of your maximized layout when exiting.
*   **Global Zoom Controls**: Easily scale font sizes and page zoom across all open tabs simultaneously.

---

## 🛠️ Deep Technical Architecture

`browse_me` is engineered using modular, object-oriented principles. Below is a high-level view of how its primary classes interact to deliver a seamless browsing experience:

*   **`auto_initialize_files()`**: The application automatically guards itself against missing data files on launch. If configuration files like `bookmarks.json`, `history.json`, `passwords.json`, or `settings.json` are absent, it auto-generates clean defaults instantly.
*   **`AdBlockInterceptor`**: A subclass of `QWebEngineUrlRequestInterceptor`. When enabled, it parses every outgoing HTTP/HTTPS request and cross-references the request hosts against a list of blacklisted advertising domains, instantly blocking matches.
*   **`CustomWebEngineView`**: Overrides `QWebEngineView` to hook into Chromium's native JavaScript requests, handles custom webpage requests (such as middle-click link openings), and listens to HTML5 fullscreen requests.
*   **`AddressLineEdit`**: Custom-styled address input inheriting from `QLineEdit`. Enforces beautiful hovering transitions, focused highlight frames, and smart text-selection loops that prevent C++ focus crashes.
*   **`AIAppWindow`**: The central coordinator (`QMainWindow`) housing the toolbars, QTabWidget, status indicators, bookmark databases, global configuration structures, and incognito routines.

---

## 🚀 Developer Setup & Configuration Guide

To protect your personal credentials, user bookmarks, and session details, all application state files (`bookmarks.json`, `history.json`, `passwords.json`, and `settings.json`) are excluded from Git via `.gitignore`. The application automatically generates clean defaults for these files upon its very first launch.

### Prerequisites

Before beginning, ensure your system meets the following requirements:

*   **Python**: Python `3.10` to `3.12` (64-bit) is highly recommended.
*   **C++ Runtime (Windows only)**: Windows requires the **Microsoft Visual C++ Redistributable for Visual Studio 2015–2022** installed. Some custom DLLs compiled with MSVC will fail to load if this is missing.
    *   👉 [Download the latest official Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe)

---

### Step 1: Clone the Repository

Clone the project repository to your local machine using git:

```bash
git clone <repository_url>
cd "Browse Me"
```

---

### Step 2: Initialize the Virtual Environment (`.venv`)

Isolate your workspace dependencies by creating a Python virtual environment.

#### 1. Create the Environment
```bash
python -m venv .venv
```

#### 2. Activate the Environment

*   **On Windows PowerShell:**
    PowerShell restricts script execution by default. To bypass this restriction for your active terminal window only, execute:
    ```powershell
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
    .venv\Scripts\Activate.ps1
    ```

*   **On Windows Command Prompt (CMD):**
    ```cmd
    .venv\Scripts\activate.bat
    ```

*   **On macOS / Linux:**
    ```bash
    source .venv/bin/activate
    ```

Once activated, your terminal prompt will be prefixed with `(.venv)`.

---

### Step 3: Install Python Dependencies

Install the core Python packages. To align perfectly with our custom binary updates in the next step, pin these exact versions:

```bash
pip install PyQt6==6.7.0 PyQt6-WebEngine==6.7.0
```

---

### Step 4: Configure Custom Qt WebEngine Binaries (Proprietary Codecs)

#### ❓ Why this step is necessary
The standard Python wheels downloaded via `pip` are compiled **without proprietary video and audio codecs** (such as H.264, AAC, and MP4) due to licensing restrictions. Without these codecs, media-heavy sites like YouTube, Vimeo, or Netflix will display "Video format not supported" or playback errors.

To enable rich media support, you must replace the default Qt WebEngine binaries in your local virtual environment with custom-compiled ones.

Choose **one** of the following binary paths to match your system:

#### 📍 Path A: Standard 6.7.0 Installation (Easiest)
This path directly matches your `6.7.0` pip installation and does not require upgrading core packages.
1. Download `Qt6.7.0-Windows-x86_64-VS2022-17.9.6-20240417.7z` (~133.8 MB) from a trusted custom Qt compiler repository (such as fsu0413's SourceForge repository).
2. Extract the archive using a tool like [7-Zip](https://7-zip.org/).

#### 📍 Path B: Upgraded 6.7.2 Installation (Recommended if 6.7.0 is unavailable)
If you prefer using newer binary lines, you can run a `6.7.2` library alongside `6.7.0` Python bindings:
1. Upgrade the underlying core binary libraries in your virtual environment:
   ```bash
   pip install PyQt6-Qt6==6.7.2 PyQt6-WebEngine-Qt6==6.7.2
   ```
2. Download `Qt6.7.2-Windows-x86_64-VS2019-16.11.37-20240621.7z` (~134.4 MB) from the custom repository. *(Do not download the VS2022 6.7.2 zip, as the author omitted the WebEngine module due to compiler errors)*.
3. Extract the archive using 7-Zip.

---

### 📂 File Replacement Instructions

Once you have downloaded and extracted your preferred archive (**Path A** or **Path B**):

1. Navigate to your project's virtual environment directory:
   `D:\Install\Python\Browse Me\.venv\Lib\site-packages\`
2. Search inside `site-packages` for the file `Qt6WebEngineCore.dll` to find the exact target directory where pip stored your binaries. This directory typically maps to:
   *   **Core Binaries**: `\.venv\Lib\site-packages\PyQt6\Qt6\bin\`
   *   **WebEngine Binaries**: `\.venv\Lib\site-packages\PyQt6_WebEngine_Qt6\Qt6\bin\`

#### 1. Overwrite the DLLs & Executable
Copy the following files from the extracted `bin/` directory and paste them into your target `site-packages` directory, overwriting the default files:
*   `Qt6WebEngineCore.dll`
*   `Qt6WebEngineWidgets.dll`
*   `QtWebEngineProcess.exe`

#### 2. Overwrite the Resources
Copy the contents of the extracted `resources/` directory and paste them into your virtual environment's target resource directory (overwriting files like `qtwebengine_resources.pak` and `icudtl.dat`):
*   **Target**: `\.venv\Lib\site-packages\PyQt6_WebEngine_Qt6\Qt6\resources\`

#### 3. Overwrite the Translations
Copy the contents of the extracted `translations/` directory and paste them into your virtual environment's translation directory:
*   **Target**: `\.venv\Lib\site-packages\PyQt6_WebEngine_Qt6\Qt6\translations\`

---

### Step 5: Run the Application

With the dependencies configured and the custom media-enabled DLLs in place, launch the application:

```bash
python browse_me.py
```

Upon running, the application will initialize and automatically generate missing local configurations (`bookmarks.json`, `settings.json`, etc.) with default values, and launch the window maximized. Try navigating to YouTube to verify that video streaming works as intended!

---

## 🧪 Running the Unit Tests

The repository includes a comprehensive, programmatic test suite to evaluate tab boundaries, URL parsing rules, local file generations, and synchronous focus flows.

### Safe Mock Backup System
To ensure running tests is non-destructive for active developers, `test_browse_me.py` implements a smart **backup guard**:
1. Upon running `setUp()`, the test suite automatically backs up your existing local `settings.json`, `history.json`, `bookmarks.json`, and `passwords.json` files in-memory and clears them.
2. During the test, a clean-room sandbox environment is populated.
3. Upon running `tearDown()`, the sandboxed test files are deleted and your original developer files are completely restored.

To run the automated tests, execute:

```bash
python -m unittest test_browse_me.py
```

---

## 🛡️ License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

*Enjoy a clean, fast, and secure browsing experience with **browse_me**!*
