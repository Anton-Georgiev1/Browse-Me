import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

# --- 1. CREATE A CUSTOM BROWSER TO HANDLE NEW TABS ---
class CustomWebEngineView(QWebEngineView):
    def __init__(self, main_window, profile, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        
        # Apply the persistent profile so login state is shared across all tabs!
        self.page = QWebEnginePage(profile, self)
        self.setPage(self.page)

    # This built-in PyQt6 method is triggered when a web link asks for a new tab/window
    def createWindow(self, windowType):
        # Tell the main application to create a new tab, and return the new browser
        return self.main_window.add_new_tab()


class AIAppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("chat_me")
        self.resize(1200, 800)

        # Set up the persistent profile to keep you logged in (from previous fix)
        self.profile = QWebEngineProfile("MyWebProfile", self)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)

        # --- 2. SET UP THE TAB WIDGET ---
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True) # Adds 'X' buttons to close tabs
        self.tabs.tabCloseRequested.connect(self.close_tab) # What happens when 'X' is clicked
        self.setCentralWidget(self.tabs)

        # Add the first initial tab
        self.add_new_tab(QUrl("https://google.com/aimode"), "Main Chat")

    def add_new_tab(self, url=None, title="Loading..."):
        # Create an instance of our custom browser
        browser = CustomWebEngineView(self, self.profile)
        
        if url:
            browser.load(url)
            
        # Add the browser to the tab widget
        index = self.tabs.addTab(browser, title)
        
        # Make the app focus on the new tab
        self.tabs.setCurrentIndex(index) 
        
        # Automatically update the tab title when the website finishes loading its title
        browser.titleChanged.connect(lambda title, view=browser: self.update_tab_title(view, title))
        
        # We MUST return the browser so the `createWindow` method knows where to send the link
        return browser 

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index != -1:
            self.tabs.setTabText(index, title)

    def close_tab(self, index):
        # Only close the tab if it is not the very last one open
        if self.tabs.count() > 1:
            self.tabs.removeTab(index)


app = QApplication(sys.argv)
window = AIAppWindow()
window.show()
sys.exit(app.exec())