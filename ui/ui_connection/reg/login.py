import os
import sys

import keyring
from PySide6.QtCore import QSettings
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QApplication, QDialog

from core.identification import login_user
from core.session import state
from ui.ui_connection.reg.register import SignUp
from ui.ui_connection.title_window import Title

from config.logger_config import log

basedir = os.path.dirname(__file__)


class Login:
    def __init__(self):

        loader = QUiLoader()

        self.ui = loader.load("ui/ui_design/login.ui")
        self.ui.setWindowTitle("MainWindow Title")
        self.ui.show()

        self.no_acc_button.clicked.connect(self.to_register)
        self.login_button.clicked.connect(self.to_login)
        self.is_remember_me_log.isChecked()
        self.sign_up_window = SignUp()


    def to_login(self):
        login_text = self.login_input.text()
        pass_text = self.password.text()
        # print(login, password)
        success, user_id = login_user(login_text, pass_text)

        if success:
            log.info(f"Successful attempt")
            state.log_in(user_id=user_id, login=login_text)
            if self.is_remember_me_log.isChecked():
                settings = QSettings()
                settings.setValue("login/last_username", login_text)
                settings.setValue("login/user_id", user_id)
                settings.setValue("login/remember_me", True)
                keyring.set_password("MyApp", str(user_id), pass_text)

            title_window = Title()
            title_window.show()
            self.close()

        # login_text = self.login.text()
        # login_user(login_text, self.pass_text)
        else:
            log.error(f"Unsuccessful attempt {user_id}")

    def to_register(self):
        self.sign_up_window.show()
        self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = Login()
    ex.show()
    sys.exit(app.exec())
