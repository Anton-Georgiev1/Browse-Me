import sys
import json
import os
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, 
                             QToolBar, QLineEdit, QMenu, QToolButton)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

# --- 1. CUSTOM BROWSER (Handles external links opening in new tabs) ---
class CustomWebEngineView(QWebEngineView):
    def __init__(self, main_window, profile, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.page = QWebEnginePage(profile, self)
        self.setPage(self.page)

    def createWindow(self, windowType):
        return self.main_window.add_new_tab()


class AIAppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("chat_me")
        self.resize(1200, 800)

        # Load Bookmarks from file
        self.bookmarks = self.load_bookmarks()

        # Set up persistent profile for login sessions
        self.profile = QWebEngineProfile("MyWebProfile", self)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        # --- 2. CREATE TOP TOOLBAR ---
        self.toolbar = QToolBar("Navigation")
        self.addToolBar(self.toolbar)

        # "New Blank Tab" Button
        new_tab_btn = QAction("➕ New Tab", self)
        new_tab_btn.triggered.connect(lambda: self.add_new_tab(QUrl("about:blank"), "New Tab"))
        self.toolbar.addAction(new_tab_btn)

        # "Bookmark This Page" Button
        add_bm_btn = QAction("⭐ Bookmark", self)
        add_bm_btn.triggered.connect(self.add_bookmark)
        self.toolbar.addAction(add_bm_btn)

        # "Bookmarks List" Dropdown Menu Button
        self.bm_button = QToolButton(self)
        self.bm_button.setText("📚 Bookmarks")
        self.bm_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.bm_menu = QMenu(self)
        self.bm_button.setMenu(self.bm_menu)
        self.toolbar.addWidget(self.bm_button)
        self.update_bookmarks_menu() # Populate the menu

        # Address / URL Bar (Essential for blank tabs!)
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Type URL here and press Enter...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        # --- 3. SET UP TABS ---
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.tab_changed) # Update URL bar when switching tabs
        self.setCentralWidget(self.tabs)

        # Add initial tab
        self.add_new_tab(QUrl("https://google.com/aimode"), "Main Chat")

    # --- TAB FUNCTIONS ---
    def add_new_tab(self, url=None, title="Loading..."):
        browser = CustomWebEngineView(self, self.profile)
        
        if url:
            browser.load(url)
            
        index = self.tabs.addTab(browser, title)
        self.tabs.setCurrentIndex(index)
        
        # Keep tab title and URL bar synced with the browser
        browser.titleChanged.connect(lambda title, view=browser: self.update_tab_title(view, title))
        browser.urlChanged.connect(lambda qurl, view=browser: self.update_url_bar(view, qurl))
        
        return browser 

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index != -1:
            self.tabs.setTabText(index, title)

    def update_url_bar(self, browser, qurl):
        # Only update the address bar if this signal comes from the currently active tab
        if browser == self.tabs.currentWidget():
            self.url_bar.setText(qurl.toString())

    def tab_changed(self, index):
        current_browser = self.tabs.widget(index)
        if current_browser:
            self.url_bar.setText(current_browser.url().toString())

    def close_tab(self, index):
        if self.tabs.count() > 1:
            self.tabs.removeTab(index)

    def navigate_to_url(self):
        url_str = self.url_bar.text().strip()
        if not url_str:
            return
        # Automatically add https:// if the user forgot to type it
        if not url_str.startswith("http://") and not url_str.startswith("https://") and not url_str.startswith("about:"):
            url_str = "https://" + url_str
            
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.load(QUrl(url_str))

    # --- BOOKMARK FUNCTIONS ---
    def load_bookmarks(self):
        if os.path.exists("bookmarks.json"):
            try:
                with open("bookmarks.json", "r") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def save_bookmarks(self):
        with open("bookmarks.json", "w") as f:
            json.dump(self.bookmarks, f, indent=4)

    def add_bookmark(self):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            url = current_browser.url().toString()
            title = current_browser.title() or url
            
            # Don't bookmark blank pages or duplicate URLs
            if url and url != "about:blank":
                if not any(b['url'] == url for b in self.bookmarks):
                    self.bookmarks.append({'title': title, 'url': url})
                    self.save_bookmarks()
                    self.update_bookmarks_menu()

    def update_bookmarks_menu(self):
        self.bm_menu.clear()
        if not self.bookmarks:
            empty_action = QAction("(No Bookmarks Saved)", self)
            empty_action.setEnabled(False)
            self.bm_menu.addAction(empty_action)
            return

        for bm in self.bookmarks:
            action = QAction(f"{bm['title']}", self)
            # When clicked, load this bookmark's URL into the active tab
            action.triggered.connect(lambda checked=False, u=bm['url']: self.load_url_in_current_tab(u))
            self.bm_menu.addAction(action)

    def load_url_in_current_tab(self, url_str):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.load(QUrl(url_str))
        else:
            self.add_new_tab(QUrl(url_str))


app = QApplication(sys.argv)
window = AIAppWindow()
window.show()
sys.exit(app.exec())