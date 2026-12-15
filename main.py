import logging
import sys

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication

from сore.identification import is_remember_me_active
from ui.ui_connection.reg.login import Login
from ui.ui_connection.title_window import Title
from Config.logger_config import log


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ],
)

def main():
    QCoreApplication.setOrganizationName("Michael_Circle")
    QCoreApplication.setApplicationName("WD_project")

    app = QApplication([])
    if is_remember_me_active():
        log.info("User recognized. Skipping Login")
        window = Title()
    else:
        log.info("No user recognized. Opening Login")
        window = Login()


    app.exec()



if __name__ == "__main__":
    main()