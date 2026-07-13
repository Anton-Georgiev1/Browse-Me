import sys
import json
import os
from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtGui import QAction, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QToolBar, 
                             QLineEdit, QMenu, QToolButton, QWidget, QHBoxLayout, 
                             QVBoxLayout, QDialog, QTreeWidget, QTreeWidgetItem, 
                             QPushButton, QLabel, QInputDialog, QStyle)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineUrlRequestInterceptor

# Global list to keep multiple windows (like incognito) alive
app_windows = []

# --- 0. IMPROVED ADBLOCK INTERCEPTOR ---
class AdBlockInterceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        # Using host-based blocking prevents legitimate scripts from breaking
        host = info.requestUrl().host().lower()
        
        # Robust list of well-known ad and tracking servers
        blocked_domains = [
            "doubleclick.net", "googleadservices.com", 
            "googlesyndication.com", "adnxs.com", 
            "popads.net", "amazon-adsystem.com",
            "advertising.com", "adx.com",
            "ad-delivery.net", "taboola.com", "outbrain.com"
        ]
        
        if any(domain in host for domain in blocked_domains):
            info.block(True)

# --- 1. CUSTOM BROWSER ---
class CustomWebEngineView(QWebEngineView):
    def __init__(self, main_window, profile, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.page = QWebEnginePage(profile, self)
        self.setPage(self.page)

    def createWindow(self, windowType):
        return self.main_window.add_new_tab()

# --- 2. ADD BOOKMARK DIALOG ---
class AddBookmarkDialog(QDialog):
    def __init__(self, title, url, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Bookmark")
        self.resize(400, 150)
        self.layout = QVBoxLayout(self)
        
        self.layout.addWidget(QLabel("Bookmark Name:"))
        self.name_input = QLineEdit(title)
        self.layout.addWidget(self.name_input)
        
        self.layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit(url)
        self.layout.addWidget(self.url_input)
        
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        self.layout.addLayout(btn_layout)
        
    def get_data(self):
        return self.name_input.text(), self.url_input.text()

# --- 3. BOOKMARK MANAGER DIALOG ---
class BookmarkManagerDialog(QDialog):
    def __init__(self, bookmarks, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Bookmarks")
        self.resize(600, 400)
        self.layout = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "URL"])
        self.tree.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self.layout.addWidget(self.tree)
        self.populate_tree(self.tree.invisibleRootItem(), bookmarks)
        self.tree.expandAll()
        
        btn_layout = QHBoxLayout()
        new_folder_btn = QPushButton("📁 New Folder")
        new_folder_btn.clicked.connect(self.add_folder)
        edit_btn = QPushButton("✏️ Edit")
        edit_btn.clicked.connect(self.edit_item)
        delete_btn = QPushButton("🗑️ Delete")
        delete_btn.clicked.connect(self.delete_item)
        save_btn = QPushButton("💾 Save Changes")
        save_btn.clicked.connect(self.accept)
        
        btn_layout.addWidget(new_folder_btn)
        btn_layout.addWidget(edit_btn)
        btn_layout.addWidget(delete_btn)
        btn_layout.addWidget(save_btn)
        self.layout.addLayout(btn_layout)

    def populate_tree(self, parent_item, items):
        for item in items:
            tree_item = QTreeWidgetItem(parent_item)
            tree_item.setText(0, item["name"])
            if item["type"] == "url":
                tree_item.setText(1, item.get("url", ""))
                tree_item.setData(0, Qt.ItemDataRole.UserRole, "url")
            else:
                tree_item.setData(0, Qt.ItemDataRole.UserRole, "folder")
                self.populate_tree(tree_item, item.get("children", []))

    def add_folder(self):
        name, ok = QInputDialog.getText(self, "New Folder", "Folder Name:")
        if ok and name:
            selected = self.tree.currentItem()
            parent = selected if selected and selected.data(0, Qt.ItemDataRole.UserRole) == "folder" else self.tree.invisibleRootItem()
            new_item = QTreeWidgetItem(parent)
            new_item.setText(0, name)
            new_item.setData(0, Qt.ItemDataRole.UserRole, "folder")
            if selected: selected.setExpanded(True)

    def edit_item(self):
        selected = self.tree.currentItem()
        if not selected: return
        old_name = selected.text(0)
        is_folder = selected.data(0, Qt.ItemDataRole.UserRole) == "folder"
        new_name, ok = QInputDialog.getText(self, "Edit Name", "Name:", QLineEdit.EchoMode.Normal, old_name)
        if ok and new_name: selected.setText(0, new_name)
        if not is_folder:
            old_url = selected.text(1)
            new_url, ok2 = QInputDialog.getText(self, "Edit URL", "URL:", QLineEdit.EchoMode.Normal, old_url)
            if ok2 and new_url: selected.setText(1, new_url)

    def delete_item(self):
        selected = self.tree.currentItem()
        if selected: (selected.parent() or self.tree.invisibleRootItem()).removeChild(selected)

    def get_data(self):
        return self._tree_to_list(self.tree.invisibleRootItem())
        
    def _tree_to_list(self, parent_item):
        items = []
        for i in range(parent_item.childCount()):
            child = parent_item.child(i)
            if child.data(0, Qt.ItemDataRole.UserRole) == "folder":
                items.append({"name": child.text(0), "type": "folder", "children": self._tree_to_list(child)})
            else:
                items.append({"name": child.text(0), "type": "url", "url": child.text(1)})
        return items


# --- 4. MAIN APPLICATION WINDOW ---
class AIAppWindow(QMainWindow):
    def __init__(self, is_incognito=False):
        super().__init__()
        self.is_incognito = is_incognito
        
        if self.is_incognito:
            self.setWindowTitle("browse_me - 🕵️ Incognito Mode")
            # Off-the-record profile (doesn't save cookies/history to disk)
            self.profile = QWebEngineProfile(self) 
        else:
            self.setWindowTitle("browse_me")
            # Set up persistent profile for logins
            self.profile = QWebEngineProfile("MyWebProfile", self)
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        self.resize(1200, 800)

        # Load Settings & Bookmarks
        self.bookmarks = self.load_bookmarks()
        self.settings = self.load_settings()

        # Initialize AdBlocker
        self.adblock_enabled = True
        self.adblock_interceptor = AdBlockInterceptor()
        self.profile.setUrlRequestInterceptor(self.adblock_interceptor)

        # Setup F12 DevTools Shortcut (Fixed Context to global application shortcut)
        self.dev_tools_window = None
        self.shortcut_f12 = QShortcut(QKeySequence("F12"), self)
        self.shortcut_f12.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.shortcut_f12.activated.connect(self.toggle_devtools)

        # --- TOOLBAR SETUP ---
        self.toolbar = QToolBar("Navigation")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        # Back, Forward, Refresh, Home (using minimal standard icons to match your image)
        back_btn = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack), "Back", self)
        back_btn.triggered.connect(self.go_back)
        self.toolbar.addAction(back_btn)

        fwd_btn = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowForward), "Forward", self)
        fwd_btn.triggered.connect(self.go_forward)
        self.toolbar.addAction(fwd_btn)

        refresh_btn = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload), "Refresh", self)
        refresh_btn.triggered.connect(self.refresh_page)
        self.toolbar.addAction(refresh_btn)

        home_btn = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_DirHomeIcon), "Home", self)
        home_btn.triggered.connect(self.go_home)
        self.toolbar.addAction(home_btn)

        # URL Bar
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Type URL here and press Enter...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        # AdBlock Toggle Button
        self.adblock_btn = QAction("🚫 Ads", self)
        self.adblock_btn.setToolTip("Toggle AdBlocker ON/OFF")
        self.adblock_btn.triggered.connect(self.toggle_adblock)
        self.toolbar.addAction(self.adblock_btn)

        # Incognito Button
        incognito_btn = QAction("🕵️", self)
        incognito_btn.setToolTip("Open New Incognito Window")
        incognito_btn.triggered.connect(self.open_incognito)
        self.toolbar.addAction(incognito_btn)

        # Font / Zoom Size Buttons
        zoom_out_btn = QAction("A-", self)
        zoom_out_btn.triggered.connect(self.zoom_out)
        self.toolbar.addAction(zoom_out_btn)

        zoom_in_btn = QAction("A+", self)
        zoom_in_btn.triggered.connect(self.zoom_in)
        self.toolbar.addAction(zoom_in_btn)

        # --- TAB WIDGET ---
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.setCentralWidget(self.tabs)

        # Corner Widget (New Tab + Bookmarks)
        self.setup_corner_widget()

        # Load Homepage on Startup
        homepage_url = self.settings.get("homepage", "https://google.com")
        self.add_new_tab(QUrl(homepage_url), "Home")

    def setup_corner_widget(self):
        corner_widget = QWidget()
        corner_layout = QHBoxLayout(corner_widget)
        corner_layout.setContentsMargins(0, 0, 0, 0) 

        # New Tab Button right beside tabs
        self.new_tab_btn = QToolButton()
        self.new_tab_btn.setText("➕")
        self.new_tab_btn.setToolTip("New Tab")
        self.new_tab_btn.clicked.connect(lambda: self.add_new_tab(QUrl("https://google.com"), "New Tab"))

        self.star_btn = QToolButton()
        self.star_btn.setText("⭐")
        self.star_btn.setToolTip("Bookmark this page")
        self.star_btn.clicked.connect(self.add_bookmark)
        
        self.bm_button = QToolButton()
        self.bm_button.setText("📚")
        self.bm_button.setToolTip("Bookmarks Menu")
        self.bm_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.bm_menu = QMenu(self)
        self.bm_button.setMenu(self.bm_menu)
        self.update_bookmarks_menu()

        corner_layout.addWidget(self.new_tab_btn)
        corner_layout.addWidget(self.star_btn)
        corner_layout.addWidget(self.bm_button)

        self.tabs.setCornerWidget(corner_widget, Qt.Corner.TopRightCorner)

    # --- DEVTOOLS / CONSOLE LOGIC ---
    def toggle_devtools(self):
        current_browser = self.tabs.currentWidget()
        if not current_browser: 
            return
        
        # If the window is open, close it
        if self.dev_tools_window and self.dev_tools_window.isVisible():
            self.dev_tools_window.close()
            self.dev_tools_window = None
            return

        # Create new Inspector Window
        self.dev_tools_window = QMainWindow(self)
        self.dev_tools_window.setWindowTitle("Developer Tools (F12)")
        dev_view = QWebEngineView(self.dev_tools_window)
        self.dev_tools_window.setCentralWidget(dev_view)
        self.dev_tools_window.resize(900, 600)
        
        # Connect current page to the inspector window
        current_browser.page().setDevToolsPage(dev_view.page())
        self.dev_tools_window.show()

    # --- INCOGNITO LOGIC ---
    def open_incognito(self):
        incognito_window = AIAppWindow(is_incognito=True)
        app_windows.append(incognito_window)
        incognito_window.show()

    # --- SETTINGS / FONT ZOOM LOGIC ---
    def load_settings(self):
        if os.path.exists("settings.json"):
            try:
                with open("settings.json", "r") as f: return json.load(f)
            except Exception: pass
        return {"homepage": "https://google.com", "zoom_level": 1.0}

    def save_settings(self):
        with open("settings.json", "w") as f:
            json.dump(self.settings, f, indent=4)

    def apply_zoom_to_all(self):
        zoom = self.settings.get("zoom_level", 1.0)
        for i in range(self.tabs.count()):
            browser = self.tabs.widget(i)
            if browser: browser.setZoomFactor(zoom)

    def zoom_in(self):
        self.settings["zoom_level"] = self.settings.get("zoom_level", 1.0) + 0.1
        self.save_settings()
        self.apply_zoom_to_all()

    def zoom_out(self):
        self.settings["zoom_level"] = self.settings.get("zoom_level", 1.0) - 0.1
        self.save_settings()
        self.apply_zoom_to_all()

    def zoom_reset(self):
        self.settings["zoom_level"] = 1.0
        self.save_settings()
        self.apply_zoom_to_all()

    # --- BROWSER NAVIGATION LOGIC ---
    def go_back(self):
        current = self.tabs.currentWidget()
        if current: current.back()

    def go_forward(self):
        current = self.tabs.currentWidget()
        if current: current.forward()

    def refresh_page(self):
        current = self.tabs.currentWidget()
        if current: current.reload()

    def toggle_adblock(self):
        self.adblock_enabled = not self.adblock_enabled
        if self.adblock_enabled:
            self.profile.setUrlRequestInterceptor(self.adblock_interceptor)
            self.adblock_btn.setText("🚫 Ads")
        else:
            self.profile.setUrlRequestInterceptor(None)
            self.adblock_btn.setText("🟢 Ads")
        
        # Reload the page to reflect the new adblock status
        self.refresh_page()

    # --- HOMEPAGE LOGIC ---
    def go_home(self):
        homepage = self.settings.get("homepage", "https://google.com")
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.load(QUrl(homepage))
        else:
            self.add_new_tab(QUrl(homepage))

    def set_home(self):
        current_browser = self.tabs.currentWidget()
        if current_browser and current_browser.url().toString() != "about:blank":
            self.settings["homepage"] = current_browser.url().toString()
            self.save_settings()
            self.statusBar().showMessage(f"Home page set to: {self.settings['homepage']}", 3000)

    # --- TAB FUNCTIONS ---
    def add_new_tab(self, url=None, title="Loading..."):
        browser = CustomWebEngineView(self, self.profile)
        # Apply your saved zoom preference to the new tab
        browser.setZoomFactor(self.settings.get("zoom_level", 1.0))
        
        if url: browser.load(url)
        index = self.tabs.addTab(browser, title)
        self.tabs.setCurrentIndex(index)
        
        browser.titleChanged.connect(lambda title, view=browser: self.update_tab_title(view, title))
        browser.urlChanged.connect(lambda qurl, view=browser: self.update_url_bar(view, qurl))
        return browser 

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index != -1: self.tabs.setTabText(index, title)

    def update_url_bar(self, browser, qurl):
        if browser == self.tabs.currentWidget(): self.url_bar.setText(qurl.toString())

    def tab_changed(self, index):
        current = self.tabs.widget(index)
        if current: self.url_bar.setText(current.url().toString())

    def close_tab(self, index):
        if self.tabs.count() > 1: self.tabs.removeTab(index)

    def navigate_to_url(self):
        url_str = self.url_bar.text().strip()
        if not url_str: return
        if not url_str.startswith("http://") and not url_str.startswith("https://") and not url_str.startswith("about:"):
            url_str = "https://" + url_str
        current = self.tabs.currentWidget()
        if current: current.load(QUrl(url_str))

    # --- BOOKMARK LOGIC ---
    def load_bookmarks(self):
        if os.path.exists("bookmarks.json"):
            try:
                with open("bookmarks.json", "r") as f:
                    data = json.load(f)
                    for item in data:
                        if "type" not in item:
                            item["type"] = "url"
                            item["name"] = item.pop("title", "Unknown")
                    return data
            except Exception: pass
        return []

    def save_bookmarks(self):
        # Don't save bookmarks from Incognito instances (Optional, but best practice)
        if self.is_incognito:
            return 
        with open("bookmarks.json", "w") as f: json.dump(self.bookmarks, f, indent=4)

    def add_bookmark(self):
        current = self.tabs.currentWidget()
        if not current: return
        url = current.url().toString()
        title = current.title() or url
        if url and url != "about:blank":
            dialog = AddBookmarkDialog(title, url, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                name, final_url = dialog.get_data()
                self.bookmarks.append({"name": name, "type": "url", "url": final_url})
                self.save_bookmarks()
                self.update_bookmarks_menu()

    def update_bookmarks_menu(self):
        self.bm_menu.clear()
        manage_action = QAction("⚙️ Manage Bookmarks...", self)
        manage_action.triggered.connect(self.open_bookmark_manager)
        self.bm_menu.addAction(manage_action)
        self.bm_menu.addSeparator()

        if not self.bookmarks:
            empty = QAction("(No Bookmarks Saved)", self)
            empty.setEnabled(False)
            self.bm_menu.addAction(empty)
        else:
            self._build_menu_recursively(self.bookmarks, self.bm_menu)

    def _build_menu_recursively(self, items, parent_menu):
        for item in items:
            if item["type"] == "folder":
                folder_menu = parent_menu.addMenu("📁 " + item["name"])
                self._build_menu_recursively(item.get("children", []), folder_menu)
            elif item["type"] == "url":
                action = QAction("🌐 " + item["name"], self)
                action.triggered.connect(lambda checked=False, u=item["url"]: self.add_new_tab(QUrl(u)))
                parent_menu.addAction(action)

    def open_bookmark_manager(self):
        dialog = BookmarkManagerDialog(self.bookmarks, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.bookmarks = dialog.get_data()
            self.save_bookmarks()
            self.update_bookmarks_menu()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AIAppWindow()
    app_windows.append(window) # Keep it in the global list so it isn't garbage collected
    window.show()
    sys.exit(app.exec())