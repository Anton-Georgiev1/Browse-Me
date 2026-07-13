import os
import sys
import json
import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QUrl, Qt, QEvent
from PyQt6.QtGui import QFocusEvent
from PyQt6.QtTest import QTest

# Import targets from main script
from browse_me import AIAppWindow, AddressLineEdit, CustomWebEngineView

# Initialize QApplication once globally for the testing process
app = QApplication.instance() or QApplication(sys.argv)

class TestBrowseMeApp(unittest.TestCase):

    def setUp(self):
        """Prepares a clean application state before each test runs"""
        self.test_files = ["bookmarks.json", "history.json", "passwords.json", "settings.json"]
        self.backups = {}
        
        # Backup user's actual files to prevent destructive testing
        for filename in self.test_files:
            if os.path.exists(filename):
                try:
                    with open(filename, "r") as f:
                        self.backups[filename] = json.load(f)
                except Exception:
                    self.backups[filename] = None
                os.remove(filename)

        # Instantiate a clean window instance
        self.window = AIAppWindow()

    def tearDown(self):
        """Cleans up testing data and restores user's original backups"""
        self.window.close()
        self.window.deleteLater()
        
        # Process the main Qt event loop several times to force cleanup of QWebEngine views,
        # pages, and profile objects so they do not cause overlap warnings on subsequent runs.
        for _ in range(10):
            app.processEvents()

        # Remove testing generated files
        for filename in self.test_files:
            if os.path.exists(filename):
                try:
                    os.remove(filename)
                except Exception:
                    pass
                
        # Restore original backups
        for filename, data in self.backups.items():
            if data is not None:
                try:
                    with open(filename, "w") as f:
                        json.dump(data, f, indent=4)
                except Exception:
                    pass

    def test_file_initialization_on_startup(self):
        """Verify files auto-initialize correctly if missing on launch"""
        # Ensure that during setup execution, files were generated
        for filename in self.test_files:
            self.assertTrue(os.path.exists(filename), f"{filename} was not generated on startup.")

        # Verify default structure inside settings.json
        with open("settings.json", "r") as f:
            settings = json.load(f)
            self.assertEqual(settings.get("homepage"), "https://google.com")
            self.assertEqual(settings.get("zoom_level"), 1.0)

    def test_url_autocomplete_and_search_resolution(self):
        """Verify the address bar formats search queries and URLs properly"""
        url_bar = self.window.url_bar
        
        # Case A: Autocomplete standard single word domains
        url_bar.setText("github")
        self.window.navigate_to_url()
        self.assertEqual(url_bar.text(), "https://github.com")

        # Case B: Autocomplete domains with trailing dot
        url_bar.setText("wikipedia.")
        self.window.navigate_to_url()
        self.assertEqual(url_bar.text(), "https://wikipedia.com")

        # Case C: Handle search queries (containing spaces)
        url_bar.setText("pyqt6 tutorial for beginners")
        self.window.navigate_to_url()
        self.assertIn("https://www.google.com/search?q=", url_bar.text())
        self.assertIn("pyqt6%20tutorial", url_bar.text())

    def test_address_bar_focus_select_all(self):
        """Ensure focusInEvent handles selection highlight securely"""
        url_bar = self.window.url_bar
        url_bar.setText("https://google.com")
        
        # Create a programmatic FocusIn event to bypass operating system window focus constraints
        focus_event = QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason)
        
        # Dispatch the event directly and synchronously to the widget
        QApplication.sendEvent(url_bar, focus_event)
        
        # Test selection exists
        self.assertTrue(url_bar._select_all_on_mouse_press)

    def test_tab_creation_and_plus_dummy_isolation(self):
        """Verify tab addition mechanics and verify '+' tab restrictions"""
        initial_tab_count = self.window.tabs.count()
        
        # The initial arrangement must have 1 Web page tab + 1 '+' tab dummy
        self.assertEqual(initial_tab_count, 2)
        
        # Trigger creation of a new tab
        self.window.add_new_tab(QUrl("https://google.com"), "New Tab")
        
        # Total tabs should now be 3 (2 normal + 1 dummy)
        self.assertEqual(self.window.tabs.count(), 3)
        self.assertEqual(self.window.tabs.tabText(2), " + ")

    def test_close_tab_restrictions(self):
        """Confirm that closing the last tab simply resets it instead of exiting"""
        # Close the active normal web page tab
        self.window.close_tab(0)
        
        # Check that we still have 1 normal tab and 1 dummy '+' tab
        self.assertEqual(self.window.tabs.count(), 2)
        self.assertNotEqual(self.window.tabs.widget(0), self.window.plus_tab)
        
        # Attempt to close the dummy "+" tab index (index 1)
        self.window.close_tab(1)
        self.assertEqual(self.window.tabs.count(), 2, "User should not be able to close the dummy '+' tab")


if __name__ == "__main__":
    unittest.main()