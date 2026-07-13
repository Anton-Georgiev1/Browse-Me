import sys
import json
import os
import urllib.parse
from datetime import datetime, timedelta
from PyQt6.QtCore import QUrl, Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QToolBar, 
                             QLineEdit, QMenu, QToolButton, QWidget, QHBoxLayout, 
                             QVBoxLayout, QDialog, QTreeWidget, QTreeWidgetItem, 
                             QPushButton, QLabel, QInputDialog, QTabBar, QMessageBox,
                             QComboBox, QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QStyle)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (QWebEngineProfile, QWebEnginePage, 
                                   QWebEngineUrlRequestInterceptor, QWebEngineSettings,
                                   QWebEngineScript)

# Global list to keep multiple windows alive
app_windows = []

# --- AUTO-INITIALIZE EXCLUDED LOCAL DATA FILES ---
def auto_initialize_files():
    """Automatically populates the missing JSON files with clean default values"""
    default_files = {
        "bookmarks.json": [],
        "history.json": [],
        "passwords.json": [],
        "settings.json": {"homepage": "https://google.com", "zoom_level": 1.0}
    }
    for filename, default_val in default_files.items():
        if not os.path.exists(filename):
            try:
                with open(filename, "w") as f:
                    json.dump(default_val, f, indent=4)
            except Exception as e:
                sys.stderr.write(f"Warning: Failed to auto-initialize file '{filename}': {e}\n")


# --- 0. HOST-BASED ADBLOCK INTERCEPTOR ---
class AdBlockInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_enabled = True  

    def interceptRequest(self, info):
        if not self.is_enabled:
            return  

        host = info.requestUrl().host().lower()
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
        
        # --- VIDEO & MEDIA SETTINGS ---
        settings = self.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        
        # Connect the fullscreen signal to our custom handler
        self.page.fullScreenRequested.connect(self.fullscreen_request)

    def fullscreen_request(self, request):
        request.accept()
        if request.toggleOn():
            self.main_window.enter_fullscreen()
        else:
            self.main_window.exit_fullscreen()

    def createWindow(self, windowType):
        return self.main_window.add_new_tab()


# --- Custom Address Line Edit styled like Firefox with smart selection ---
class AddressLineEdit(QLineEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._select_all_on_mouse_press = False

        # Apply a modern stylesheet to match the Firefox aesthetic and enforce selection colors
        self.setStyleSheet("""
            QLineEdit {
                background-color: #f0f0f4;
                border: 1px solid transparent;
                border-radius: 10px;
                padding: 5px 12px;
                color: #1c1b1f;
                font-size: 13px;
                font-family: "Segoe UI", Arial, sans-serif;
                selection-background-color: #a8c7fa;
                selection-color: #1c1b1f;
            }
            QLineEdit:hover {
                background-color: #e5e5eb;
            }
            QLineEdit:focus {
                background-color: #ffffff;
                border: 2px solid #005fb8;
                padding: 4px 11px;
                selection-background-color: #a8c7fa;
                selection-color: #1c1b1f;
            }
        """)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._select_all_on_mouse_press = True

    def mousePressEvent(self, event):
        if self._select_all_on_mouse_press:
            self._select_all_on_mouse_press = False
            # Select backwards from the end to the start.
            # This selects all text, places the cursor at index 0, and keeps the URL left-scrolled.
            QTimer.singleShot(0, lambda: self.setSelection(len(self.text()), -len(self.text())))
        else:
            # Place the cursor normally on any subsequent click
            super().mousePressEvent(event)


# --- 2. DIALOGS (Bookmarks, History, Clear Data, Passwords) ---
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

class HistoryDialog(QDialog):
    def __init__(self, history, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Browsing History")
        self.resize(750, 500)
        self.layout = QVBoxLayout(self)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Title", "URL", "Time"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.layout.addWidget(self.tree)
        
        categories = {
            "Today": QTreeWidgetItem(self.tree, ["Today"]),
            "Yesterday": QTreeWidgetItem(self.tree, ["Yesterday"]),
            "This Week": QTreeWidgetItem(self.tree, ["This Week"]),
            "This Month": QTreeWidgetItem(self.tree, ["This Month"]),
            "Older": QTreeWidgetItem(self.tree, ["Older"])
        }
        
        for cat in categories.values():
            cat.setExpanded(True)
            
        now = datetime.now()
        
        for item in reversed(history):
            ts = item.get("timestamp", now.timestamp())
            dt = datetime.fromtimestamp(ts)
            delta = (now.date() - dt.date()).days
            
            if delta == 0: cat_key = "Today"
            elif delta == 1: cat_key = "Yesterday"
            elif delta < 7: cat_key = "This Week"
            elif delta < 30: cat_key = "This Month"
            else: cat_key = "Older"
                
            parent_node = categories[cat_key]
            QTreeWidgetItem(parent_node, [
                item.get("title", "Unknown"),
                item.get("url", ""),
                dt.strftime("%Y-%m-%d %H:%M:%S")
            ])
            
        for i in range(self.tree.topLevelItemCount()):
            top_item = self.tree.topLevelItem(i)
            if top_item.childCount() == 0:
                top_item.setHidden(True)
                
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        self.layout.addWidget(close_btn)

class ClearDataDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clear Browsing Data")
        self.resize(350, 200)
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Time range:"))
        self.time_combo = QComboBox()
        self.time_combo.addItems(["Last hour", "Last 24 hours", "Last 7 days", "Last 4 weeks", "All time"])
        layout.addWidget(self.time_combo)
        
        self.chk_history = QCheckBox("Browsing history")
        self.chk_history.setChecked(True)
        layout.addWidget(self.chk_history)
        
        self.chk_cookies = QCheckBox("Cookies and other site data")
        self.chk_cookies.setChecked(True)
        layout.addWidget(self.chk_cookies)
        
        self.chk_cache = QCheckBox("Cached images and files")
        self.chk_cache.setChecked(True)
        layout.addWidget(self.chk_cache)
        
        btns = QHBoxLayout()
        ok_btn = QPushButton("Clear data")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        
        layout.addLayout(btns)
        
    def get_data(self):
        return {
            "time_index": self.time_combo.currentIndex(),
            "history": self.chk_history.isChecked(),
            "cookies": self.chk_cookies.isChecked(),
            "cache": self.chk_cache.isChecked()
        }

class PasswordManagerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Password Manager")
        self.resize(700, 450)
        self.layout = QVBoxLayout(self)
        
        self.passwords = self.load_passwords()
        
        self.table = QTableWidget(len(self.passwords), 3)
        self.table.setHorizontalHeaderLabels(["Website / Domain", "Username", "Password"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.layout.addWidget(self.table)
        
        self.populate_table()
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("➕ Add Entry")
        add_btn.clicked.connect(self.add_entry)
        del_btn = QPushButton("🗑️ Delete Selected")
        del_btn.clicked.connect(self.delete_entry)
        save_btn = QPushButton("💾 Save Changes")
        save_btn.clicked.connect(self.save_changes)
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(del_btn)
        save_btn.clicked.connect(self.save_changes)
        self.layout.addLayout(btn_layout)
        
    def load_passwords(self):
        if os.path.exists("passwords.json"):
            try:
                with open("passwords.json", "r") as f: return json.load(f)
            except: pass
        return []
        
    def populate_table(self):
        self.table.setRowCount(len(self.passwords))
        for i, p in enumerate(self.passwords):
            self.table.setItem(i, 0, QTableWidgetItem(p.get("url", "")))
            self.table.setItem(i, 1, QTableWidgetItem(p.get("username", "")))
            self.table.setItem(i, 2, QTableWidgetItem(p.get("password", "")))
            
    def add_entry(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem("https://"))
        self.table.setItem(row, 1, QTableWidgetItem(""))
        self.table.setItem(row, 2, QTableWidgetItem(""))
        
    def delete_entry(self):
        rows = sorted(set(item.row() for item in self.table.selectedItems()), reverse=True)
        for row in rows:
            self.table.removeRow(row)
            
    def save_changes(self):
        new_passwords = []
        for row in range(self.table.rowCount()):
            url_item = self.table.item(row, 0)
            user_item = self.table.item(row, 1)
            pass_item = self.table.item(row, 2)
            if url_item and user_item and pass_item:
                new_passwords.append({
                    "url": url_item.text(),
                    "username": user_item.text(),
                    "password": pass_item.text()
                })
        with open("passwords.json", "w") as f:
            json.dump(new_passwords, f, indent=4)
        self.accept()


# --- 3. MAIN APPLICATION WINDOW ---
class AIAppWindow(QMainWindow):
    def __init__(self, is_incognito=False):
        super().__init__()
        self.is_incognito = is_incognito
        self._was_maximized = True  # Default to True so fullscreen restorations maximize cleanly
        self._is_closing_tab = False  # Track when a tab deletion is in progress

        # Auto-initialize local data files on setup if not running incognito
        if not self.is_incognito:
            auto_initialize_files()

        if self.is_incognito:
            self.setWindowTitle("browse_me - 🕵️ Incognito Mode")
            self.profile = QWebEngineProfile(self)  
        else:
            self.setWindowTitle("browse_me")
            self.profile = QWebEngineProfile("MyWebProfile", self)
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        self.resize(1200, 800)

        self.bookmarks = self.load_bookmarks()
        self.settings = self.load_settings()
        self.history = [] if self.is_incognito else self.load_history()

        self.adblock_interceptor = AdBlockInterceptor(self)
        self.profile.setUrlRequestInterceptor(self.adblock_interceptor)

        # Inject YouTube video ad-skipper script
        self.setup_adblock_scripts()

        # --- TOOLBAR SETUP ---
        self.toolbar = QToolBar("Navigation")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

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

        # Use our custom AddressLineEdit subclass here
        self.url_bar = AddressLineEdit()
        self.url_bar.setPlaceholderText("Type URL here and press Enter...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        translate_btn = QAction("🌍 Translate to English", self)
        translate_btn.triggered.connect(self.translate_page)
        self.toolbar.addAction(translate_btn)

        self.adblock_btn = QAction("🛡️ AdBlock: ON", self)
        self.adblock_btn.triggered.connect(self.toggle_adblock)
        self.toolbar.addAction(self.adblock_btn)

        incognito_btn = QAction("🕵️ Incognito", self)
        incognito_btn.triggered.connect(self.open_incognito)
        self.toolbar.addAction(incognito_btn)

        # --- TABS SETUP ---
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)  
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)  # Enable dragging and re-ordering of tabs
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.setCentralWidget(self.tabs)

        # --- ADD "DUMMY" NEW TAB BUTTON ---
        self.plus_tab = QWidget()
        self.tabs.addTab(self.plus_tab, " + ")
        self.trigger_update_plus_button()

        self.setup_corner_widget()

        # Load Homepage on Startup
        homepage_url = self.settings.get("homepage", "https://google.com")
        self.add_new_tab(QUrl(homepage_url), "Home")

        # --- CONNECT SIGNALS AFTER INITIAL TAB CREATION ---
        # This prevents the initial tab-indexing trigger from opening a duplicate startup tab.
        self.tabs.currentChanged.connect(self.tab_changed)
        self.tabs.tabBar().tabMoved.connect(self.handle_tab_moved)

    def setup_adblock_scripts(self):
        """Injects a lightweight JavaScript observer into the profile to instantly skip YouTube stream ads"""
        yt_script = QWebEngineScript()
        yt_script.setName("YoutubeAdSkipper")
        yt_script.setSourceCode("""
            (function() {
                'use strict';
                const checkInterval = 250;
                
                function skipAd() {
                    const skipButtons = [
                        '.ytp-ad-skip-button',
                        '.ytp-ad-skip-button-modern',
                        '.ytp-skip-ad-button',
                        'button[aria-label^="Skip ad"]'
                    ];
                    for (const selector of skipButtons) {
                        const button = document.querySelector(selector);
                        if (button && button.offsetParent !== null) {
                            button.click();
                        }
                    }
                    
                    const video = document.querySelector('video');
                    const isAdShowing = document.querySelector('.ad-showing, .ad-interrupting');
                    if (video && isAdShowing) {
                        video.playbackRate = 16.0;
                        video.currentTime = video.duration - 0.1;
                    }
                    
                    const overlayAds = document.querySelectorAll('.ytp-ad-overlay-slot, .ytp-ad-overlay-close-container, .ytp-ad-overlay-close-button');
                    for (const overlay of overlayAds) {
                        overlay.style.visibility = 'hidden';
                        overlay.style.display = 'none';
                    }
                }
                
                setInterval(skipAd, checkInterval);
            })();
        """)
        yt_script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        yt_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        yt_script.setRunsOnSubFrames(True)
        self.profile.scripts().insert(yt_script)

    def setup_corner_widget(self):
        corner_widget = QWidget()
        corner_layout = QHBoxLayout(corner_widget)
        corner_layout.setContentsMargins(0, 0, 0, 0) 

        self.star_btn = QToolButton()
        self.star_btn.setText("⭐")
        self.star_btn.clicked.connect(self.add_bookmark)
        
        self.bm_button = QToolButton()
        self.bm_button.setText("📚")
        self.bm_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.bm_menu = QMenu(self)
        self.bm_button.setMenu(self.bm_menu)
        self.update_bookmarks_menu()

        self.menu_btn = QToolButton()
        self.menu_btn.setText("☰")
        self.menu_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.app_menu = QMenu(self)
        self.menu_btn.setMenu(self.app_menu)
        self.build_app_menu()

        corner_layout.addWidget(self.star_btn)
        corner_layout.addWidget(self.bm_button)
        corner_layout.addWidget(self.menu_btn)

        self.tabs.setCornerWidget(corner_widget, Qt.Corner.TopRightCorner)

    def build_app_menu(self):
        self.app_menu.clear()

        dev_action = QAction("🛠️ Open Developer Console", self)
        dev_action.triggered.connect(self.open_devtools)
        self.app_menu.addAction(dev_action)
        
        pwd_action = QAction("🔑 Password Manager", self)
        pwd_action.triggered.connect(self.open_password_manager)
        self.app_menu.addAction(pwd_action)

        self.app_menu.addSeparator()

        set_home_action = QAction("📌 Set Current Page as Home", self)
        set_home_action.triggered.connect(self.set_home)
        self.app_menu.addAction(set_home_action)

        self.app_menu.addSeparator()

        zoom_in_act = QAction("🔍 Zoom In", self)
        zoom_in_act.triggered.connect(self.zoom_in)
        self.app_menu.addAction(zoom_in_act)

        zoom_out_act = QAction("🔍 Zoom Out", self)
        zoom_out_act.triggered.connect(self.zoom_out)
        self.app_menu.addAction(zoom_out_act)

        zoom_reset_act = QAction("🔍 Reset Zoom (Default)", self)
        zoom_reset_act.triggered.connect(self.zoom_reset)
        self.app_menu.addAction(zoom_reset_act)

        self.app_menu.addSeparator()

        history_act = QAction("🕒 View History", self)
        history_act.triggered.connect(self.show_history)
        self.app_menu.addAction(history_act)

        clear_data_act = QAction("🗑️ Clear Browsing Data", self)
        clear_data_act.triggered.connect(self.clear_browsing_data)
        self.app_menu.addAction(clear_data_act)

    # --- HTML5 FULLSCREEN HANDLERS ---
    def enter_fullscreen(self):
        if not self.isFullScreen():
            self._was_maximized = self.isMaximized() 
            self.toolbar.setVisible(False)
            self.tabs.tabBar().setVisible(False)
            self.showFullScreen()
            
            # Transfer keyboard focus natively to the webpage view so Chromium's native Esc key listener exits full screen.
            current = self.tabs.currentWidget()
            if current and isinstance(current, CustomWebEngineView):
                QTimer.singleShot(100, current.setFocus)

    def exit_fullscreen(self):
        self.toolbar.setVisible(True)
        self.tabs.tabBar().setVisible(True)
        
        self.showNormal() 
        if self._was_maximized:
            self.showMaximized() 

    # --- APP FUNCTIONS ---
    def open_devtools(self):
        self.add_new_tab(QUrl("http://127.0.0.1:9222"), "DevTools")

    def open_password_manager(self):
        dialog = PasswordManagerDialog(self)
        dialog.exec()

    def translate_page(self):
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView):
            url = current.url().toString()
            if url and not url.startswith("https://translate.google.com"):
                trans_url = f"https://translate.google.com/translate?sl=auto&tl=en&u={url}"
                current.load(QUrl(trans_url))

    def load_history(self):
        if os.path.exists("history.json"):
            try:
                with open("history.json", "r") as f: return json.load(f)
            except: pass
        return []

    def save_history(self):
        if self.is_incognito: return
        with open("history.json", "w") as f:
            json.dump(self.history[-1000:], f, indent=4)

    def add_to_history(self, title, url):
        if self.is_incognito or not url or url == "about:blank" or url.startswith("http://127.0.0.1"): 
            return
        if self.history and self.history[-1]["url"] == url: 
            return 
        
        self.history.append({
            "title": title, 
            "url": url,
            "timestamp": datetime.now().timestamp()
        })
        self.save_history()

    def show_history(self):
        dialog = HistoryDialog(self.history, self)
        dialog.exec()

    def clear_browsing_data(self):
        dialog = ClearDataDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            opts = dialog.get_data()
            now = datetime.now()
            
            if opts["time_index"] == 4:
                if opts["history"]:
                    self.history = []
                    self.save_history()
            else:
                if opts["time_index"] == 0: cutoff = now - timedelta(hours=1)
                elif opts["time_index"] == 1: cutoff = now - timedelta(days=1)
                elif opts["time_index"] == 2: cutoff = now - timedelta(days=7)
                elif opts["time_index"] == 3: cutoff = now - timedelta(weeks=4)
                
                cutoff_ts = cutoff.timestamp()
                
                if opts["history"]:
                    self.history = [h for h in self.history if h.get("timestamp", 0) < cutoff_ts]
                    self.save_history()
            
            if opts["cache"]:
                self.profile.clearHttpCache()
                
            if opts["cookies"]:
                self.profile.cookieStore().deleteAllCookies()
                
            self.statusBar().showMessage("Browsing Data Cleared Successfully!", 4000)

    def open_incognito(self):
        incognito_window = AIAppWindow(is_incognito=True)
        app_windows.append(incognito_window)
        incognito_window.showMaximized()

    def load_settings(self):
        if os.path.exists("settings.json"):
            try:
                with open("settings.json", "r") as f: return json.load(f)
            except: pass
        return {"homepage": "https://google.com", "zoom_level": 1.0}

    def save_settings(self):
        with open("settings.json", "w") as f: json.dump(self.settings, f, indent=4)

    def apply_zoom_to_all(self):
        zoom = self.settings.get("zoom_level", 1.0)
        for i in range(self.tabs.count() - 1): # Ignore + tab
            browser = self.tabs.widget(i)
            if browser and isinstance(browser, CustomWebEngineView): 
                browser.setZoomFactor(zoom)

    def zoom_in(self):
        self.settings["zoom_level"] = self.settings.get("zoom_level", 1.0) + 0.1
        self.save_settings()
        self.apply_zoom_to_all()
        self.statusBar().showMessage(f"Zoom: {int(self.settings['zoom_level']*100)}%", 2000)

    def zoom_out(self):
        self.settings["zoom_level"] = self.settings.get("zoom_level", 1.0) - 0.1
        self.save_settings()
        self.apply_zoom_to_all()
        self.statusBar().showMessage(f"Zoom: {int(self.settings['zoom_level']*100)}%", 2000)

    def zoom_reset(self):
        self.settings["zoom_level"] = 1.0
        self.save_settings()
        self.apply_zoom_to_all()
        self.statusBar().showMessage("Zoom Reset to Default (100%)", 2000)

    def go_back(self):
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView): 
            current.back()
            # Defer focus shift securely to prevent layout/C++ focus thread crashes
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)

    def go_forward(self):
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView): 
            current.forward()
            # Defer focus shift securely to prevent layout/C++ focus thread crashes
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)

    def refresh_page(self):
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView): 
            current.reload()
            # Defer focus shift securely to prevent layout/C++ focus thread crashes
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)

    def toggle_adblock(self):
        self.adblock_interceptor.is_enabled = not self.adblock_interceptor.is_enabled
        if self.adblock_interceptor.is_enabled:
            self.adblock_btn.setText("🛡️ AdBlock: ON")
        else:
            self.adblock_btn.setText("⚠️ AdBlock: OFF")
        self.refresh_page()

    def go_home(self):
        homepage = self.settings.get("homepage", "https://google.com")
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView): 
            current.load(QUrl(homepage))
            # Defer focus shift securely to prevent layout/C++ focus thread crashes
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)
        else: 
            self.add_new_tab(QUrl(homepage))

    def set_home(self):
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView) and current.url().toString() != "about:blank":
            self.settings["homepage"] = current.url().toString()
            self.save_settings()
            self.statusBar().showMessage(f"Home page successfully set to: {self.settings['homepage']}", 4000)

    # --- TAB FUNCTIONS ---
    def trigger_update_plus_button(self):
        """Asynchronously triggers the button refresh to avoid race conditions with tab layout"""
        QTimer.singleShot(0, self._update_plus_tab_close_button)

    def _update_plus_tab_close_button(self):
        """Removes the tiny 'x' (close button) specifically from the '+' tab"""
        last_index = self.tabs.count() - 1
        if last_index >= 0:
            self.tabs.tabBar().setTabButton(last_index, QTabBar.ButtonPosition.RightSide, None)
            self.tabs.tabBar().setTabButton(last_index, QTabBar.ButtonPosition.LeftSide, None)

    def handle_tab_moved(self, from_idx, to_idx):
        """Block the user from moving the dummy '+' tab, or dragging other tabs past it."""
        last_idx = self.tabs.count() - 1
        if from_idx == last_idx or to_idx == last_idx:
            # Revert the tab swap silently without triggering infinite recursion loops
            self.tabs.tabBar().blockSignals(True)
            self.tabs.tabBar().moveTab(to_idx, from_idx)
            self.tabs.tabBar().blockSignals(False)
        self.trigger_update_plus_button()

    def add_new_tab(self, url=None, title="Loading..."):
        browser = CustomWebEngineView(self, self.profile)
        browser.setZoomFactor(self.settings.get("zoom_level", 1.0))
        
        if url: browser.load(url)
        
        # Insert the new tab right BEFORE the "+" tab
        index = self.tabs.insertTab(self.tabs.count() - 1, browser, title)
        self.tabs.setCurrentIndex(index)
        
        browser.titleChanged.connect(lambda title, view=browser: self.update_tab_title(view, title))
        browser.urlChanged.connect(lambda qurl, view=browser: self.update_url_bar(view, qurl))
        browser.loadFinished.connect(lambda ok, view=browser: self.on_load_finished(ok, view))
        
        self.trigger_update_plus_button()
        return browser 

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index != -1: self.tabs.setTabText(index, title)

    def on_load_finished(self, ok, browser):
        if ok: self.add_to_history(browser.title(), browser.url().toString())

    def update_url_bar(self, browser, qurl):
        if browser == self.tabs.currentWidget(): 
            self.url_bar.setText(qurl.toString())
            self.url_bar.setCursorPosition(0)

    def tab_changed(self, index):
        # Check if the active tab index has shifted to the dummy "+" tab
        if index == self.tabs.count() - 1:
            # If this shift was triggered by a tab close, redirect selection to the previous tab on the left
            if getattr(self, '_is_closing_tab', False):
                if index > 0:
                    self.tabs.setCurrentIndex(index - 1)
            else:
                # Otherwise, if the user clicked the "+" tab manually, spawn a new tab
                homepage_url = self.settings.get("homepage", "https://google.com")
                self.add_new_tab(QUrl(homepage_url), "New Tab")
            return
            
        current = self.tabs.widget(index)
        if current and isinstance(current, CustomWebEngineView): 
            self.url_bar.setText(current.url().toString())
            self.url_bar.setCursorPosition(0)
            
            # Defer focus shift securely to prevent layout/C++ focus thread crashes on tab change
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)

    def close_tab(self, index):
        # Prevent the user from closing the "+" tab
        if index == self.tabs.count() - 1:
            return 
            
        widget_to_remove = self.tabs.widget(index)
        if not widget_to_remove:
            return

        # Enable the closing flag before modifying the tab bar
        self._is_closing_tab = True

        # If it's the very last normal tab being closed, just create a new blank one with the home page
        if self.tabs.count() == 2: 
            homepage_url = self.settings.get("homepage", "https://google.com")
            self.add_new_tab(QUrl(homepage_url), "New Tab")
            
        self.tabs.removeTab(index)
        widget_to_remove.deleteLater()
        
        self.trigger_update_plus_button()
        
        # Reset the closing flag
        self._is_closing_tab = False

    def navigate_to_url(self):
        url_str = self.url_bar.text().strip()
        if not url_str: return
        
        # Parse inputs to complete protocols and autocomplete single domains or handle search queries
        if not url_str.startswith("http://") and not url_str.startswith("https://") and not url_str.startswith("about:"):
            # Check for multiple words with spaces (likely a search engine query)
            if " " in url_str:
                query = urllib.parse.quote(url_str)
                url_str = f"https://www.google.com/search?q={query}"
            else:
                # Handle single word completion
                if url_str.endswith("."):
                    url_str = url_str.rstrip(".") + ".com"
                elif "." not in url_str:
                    url_str = url_str + ".com"
                    
                url_str = "https://" + url_str
                
        current = self.tabs.currentWidget()
        if current and isinstance(current, CustomWebEngineView): 
            current.load(QUrl(url_str))
            
            # Synchronously show the resolved URL in the input bar
            self.url_bar.setText(url_str)
            self.url_bar.setCursorPosition(0)
            
            # Defer focus shift securely to prevent layout/C++ focus thread crashes
            QTimer.singleShot(0, self.url_bar.clearFocus)
            QTimer.singleShot(0, lambda: current.setFocus() if current else None)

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
            except: pass
        return []

    def save_bookmarks(self):
        if self.is_incognito: return 
        with open("bookmarks.json", "w") as f: json.dump(self.bookmarks, f, indent=4)

    def add_bookmark(self):
        current = self.tabs.currentWidget()
        if not current or not isinstance(current, CustomWebEngineView): return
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
    os.environ["QTWEBENGINE_REMOTE_DEBUGGING"] = "9222"
    
    # Run standalone initializations if running main script directly
    auto_initialize_files()
    
    app = QApplication(sys.argv)
    window = AIAppWindow()
    app_windows.append(window) 
    window.showMaximized()
    sys.exit(app.exec())