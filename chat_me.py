import sys
import json
import os
from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QToolBar, 
                             QLineEdit, QMenu, QToolButton, QWidget, QHBoxLayout, 
                             QVBoxLayout, QDialog, QTreeWidget, QTreeWidgetItem, 
                             QPushButton, QLabel, QInputDialog)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

# --- 1. CUSTOM BROWSER (Handles external links) ---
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

# --- 3. BOOKMARK MANAGER DIALOG (Folders, Edit, Delete, Drag/Drop) ---
class BookmarkManagerDialog(QDialog):
    def __init__(self, bookmarks, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Bookmarks")
        self.resize(600, 400)
        
        self.layout = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "URL"])
        
        # Enable Drag and Drop so you can easily move items in and out of folders!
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
            # If a folder is selected, add inside it. Otherwise, add to root.
            parent = selected if selected and selected.data(0, Qt.ItemDataRole.UserRole) == "folder" else self.tree.invisibleRootItem()
            new_item = QTreeWidgetItem(parent)
            new_item.setText(0, name)
            new_item.setData(0, Qt.ItemDataRole.UserRole, "folder")
            if selected:
                selected.setExpanded(True)

    def edit_item(self):
        selected = self.tree.currentItem()
        if not selected: return
        
        old_name = selected.text(0)
        is_folder = selected.data(0, Qt.ItemDataRole.UserRole) == "folder"
        
        new_name, ok = QInputDialog.getText(self, "Edit Name", "Name:", QLineEdit.EchoMode.Normal, old_name)
        if ok and new_name:
            selected.setText(0, new_name)
            
        if not is_folder:
            old_url = selected.text(1)
            new_url, ok2 = QInputDialog.getText(self, "Edit URL", "URL:", QLineEdit.EchoMode.Normal, old_url)
            if ok2 and new_url:
                selected.setText(1, new_url)

    def delete_item(self):
        selected = self.tree.currentItem()
        if selected:
            (selected.parent() or self.tree.invisibleRootItem()).removeChild(selected)

    def get_data(self):
        return self._tree_to_list(self.tree.invisibleRootItem())
        
    def _tree_to_list(self, parent_item):
        items = []
        for i in range(parent_item.childCount()):
            child = parent_item.child(i)
            item_type = child.data(0, Qt.ItemDataRole.UserRole)
            if item_type == "folder":
                items.append({
                    "name": child.text(0),
                    "type": "folder",
                    "children": self._tree_to_list(child)
                })
            else:
                items.append({
                    "name": child.text(0),
                    "type": "url",
                    "url": child.text(1)
                })
        return items

# --- 4. MAIN APPLICATION WINDOW ---
class AIAppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("chat_me")
        self.resize(1200, 800)

        self.bookmarks = self.load_bookmarks()
        self.profile = QWebEngineProfile("MyWebProfile", self)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        # Main Toolbar (Only Address Bar & New Tab left here)
        self.toolbar = QToolBar("Navigation")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        new_tab_btn = QAction("➕ New Tab", self)
        new_tab_btn.triggered.connect(lambda: self.add_new_tab(QUrl("about:blank"), "New Tab"))
        self.toolbar.addAction(new_tab_btn)

        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Type URL here and press Enter...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        # Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.setCentralWidget(self.tabs)

        # --- CORNER WIDGET: Star and Bookmark Menu next to tabs ---
        self.setup_corner_widget()

        self.add_new_tab(QUrl("https://google.com/aimode"), "Main Chat")

    def setup_corner_widget(self):
        corner_widget = QWidget()
        corner_layout = QHBoxLayout(corner_widget)
        corner_layout.setContentsMargins(0, 0, 0, 0) # Remove padding

        # Star Button
        self.star_btn = QToolButton()
        self.star_btn.setText("⭐")
        self.star_btn.setToolTip("Bookmark this page")
        self.star_btn.clicked.connect(self.add_bookmark)
        
        # Bookmark Menu Button
        self.bm_button = QToolButton()
        self.bm_button.setText("📚")
        self.bm_button.setToolTip("Bookmarks Menu")
        self.bm_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.bm_menu = QMenu(self)
        self.bm_button.setMenu(self.bm_menu)
        self.update_bookmarks_menu()

        corner_layout.addWidget(self.star_btn)
        corner_layout.addWidget(self.bm_button)

        # Attach the layout to the right side of the tab bar
        self.tabs.setCornerWidget(corner_widget, Qt.Corner.TopRightCorner)

    # --- TAB FUNCTIONS ---
    def add_new_tab(self, url=None, title="Loading..."):
        browser = CustomWebEngineView(self, self.profile)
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
        if browser == self.tabs.currentWidget():
            self.url_bar.setText(qurl.toString())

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
                    # Upgrade old bookmarks if they exist
                    for item in data:
                        if "type" not in item:
                            item["type"] = "url"
                            item["name"] = item.pop("title", "Unknown")
                    return data
            except Exception: pass
        return []

    def save_bookmarks(self):
        with open("bookmarks.json", "w") as f:
            json.dump(self.bookmarks, f, indent=4)

    def add_bookmark(self):
        current_browser = self.tabs.currentWidget()
        if not current_browser: return
        
        url = current_browser.url().toString()
        title = current_browser.title() or url
        
        if url and url != "about:blank":
            dialog = AddBookmarkDialog(title, url, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                name, final_url = dialog.get_data()
                self.bookmarks.append({
                    "name": name,
                    "type": "url",
                    "url": final_url
                })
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
                action.triggered.connect(lambda checked, u=item["url"]: self.load_url_in_current_tab(u))
                parent_menu.addAction(action)

    def open_bookmark_manager(self):
        dialog = BookmarkManagerDialog(self.bookmarks, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.bookmarks = dialog.get_data()
            self.save_bookmarks()
            self.update_bookmarks_menu()

    def load_url_in_current_tab(self, url_str):
        current_browser = self.tabs.currentWidget()
        if current_browser: current_browser.load(QUrl(url_str))
        else: self.add_new_tab(QUrl(url_str))


app = QApplication(sys.argv)
window = AIAppWindow()
window.show()
sys.exit(app.exec())