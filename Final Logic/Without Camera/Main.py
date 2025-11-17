from TestUI import RulesPopup
from CameraIntegration import detect_single_card

from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtCore import Qt, QTimer
import sys

if __name__ == '__main__':
    app = QApplication(sys.argv)
    detect_single_card()
    rules_popup = RulesPopup()
    rules_popup.show()
    sys.exit(app.exec())
