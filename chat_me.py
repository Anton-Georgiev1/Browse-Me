import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineWidgets import QWebEngineView

class AIAppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("chat_me")
        self.resize(1200, 800)

        # Create the embedded web view framework
        self.browser = QWebEngineView()

        # Load the standard web interface for Gemini
        self.browser.load(QUrl("https://google.com/aimode"))

        self.setCentralWidget(self.browser)

app = QApplication(sys.argv)
window = AIAppWindow()
window.show()
sys.exit(app.exec())
