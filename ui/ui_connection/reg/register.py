import os
import sys

import keyring
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from config.logger_config import log
from core.identification import register_user
from core.session import state
from ui.ui_connection.title_window import Title

basedir = os.path.dirname(__file__)

class SignUp:
    def __init__(self):
        loader = QUiLoader()

        self.ui = loader.load("ui/ui_design/register.ui")
        self.ui.setWindowTitle("MainWindow Title")
        self.ui.show()

        self.ui.sign_up_button.clicked.connect(self.sign_up)
        self.title_window = None

    def sign_up(self):
        login_text = self.ui.login.text()
        conf_text = self.ui.confirm_password.text()
        pass_text = self.ui.password.text()
        nickname = self.ui.nickname.text()

        if pass_text == conf_text:
            success, user_id = register_user(login_text, conf_text, nickname)  # Add error handlers

            if success:
                print("111")
                state.log_in(user_id=user_id, login=login_text)
                if self.ui.is_remember_me_reg.isChecked():
                    settings = QSettings()
                    settings.setValue("login/last_username", login_text)
                    settings.setValue("login/user_id", user_id)
                    settings.setValue("login/remember_me", True)
                    keyring.set_password("MyApp", str(user_id), pass_text)

                self.ui.close()
                self.title_window = Title()

            else:
                log.error(f"Unsuccessful attempt {user_id}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = SignUp()
    sys.exit(app.exec())
