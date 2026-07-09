import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineWidgets import QWebEngineView
# IMPORTANT: Import QWebEngineProfile and QWebEnginePage
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage 

class AIAppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("chat_me")
        self.resize(1200, 800)

        # Create the embedded web view framework
        self.browser = QWebEngineView()

        # --- NEW CODE TO KEEP YOU LOGGED IN ---
        # 1. Create a persistent profile by giving it a storage name (e.g., "MyWebProfile")
        self.profile = QWebEngineProfile("MyWebProfile", self.browser)
        
        # 2. Force the browser to save cookies to your disk
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        
        # 3. Create a custom web page object that uses this persistent profile
        self.page = QWebEnginePage(self.profile, self.browser)
        
        # 4. Apply the page to your browser view
        self.browser.setPage(self.page)
        # -------------------------------------

        # Load the standard web interface for Gemini
        self.browser.load(QUrl("https://google.com/aimode"))

        self.setCentralWidget(self.browser)

app = QApplication(sys.argv)
window = AIAppWindow()
window.show()
sys.exit(app.exec())