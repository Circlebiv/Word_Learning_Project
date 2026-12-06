from PyQt6 import uic
from PyQt6.QtGui import QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import QApplication, QMainWindow, QDialog, QHeaderView, QTableWidgetItem, QPushButton, \
    QAbstractItemView
from PyQt6.QtCore import Qt, QSettings
from Core.search import search_in_dictionary
from Core.session import state, UserSession
from Core.word_operations import add_user_word, get_all_user_words, add_folder, generate_new_folder_index, \
    get_user_folders, get_folder_id, get_folder_name, del_user_word, del_user_folder
from Core.identification import forget_user

from Config.logger_config import log


class Title(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings()

        self.user_id = state.get_user_id()
        log.info(f"Got user_id: {self.user_id}")

        uic.loadUi('UI/UI_Design/title1.ui', self)
        self.search_switcher.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
        self.main_switcher.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(1))
        self.options_switcher.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(2))
        self.search_button.clicked.connect(self.search_function)

        self.selected_table = self.table_chooser.currentText()

        self.is_phrasal.setChecked(False)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["Word", "Translation", "Word progress", "Last review"])

        self.treeView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.treeView.setModel(self.model)

        self.to_fill_tree()
        # self.searchline.textChanged.connect(self.search_function)

        self.searched_words_table.setSortingEnabled(True)  # Sorting with click on heading

        self.forget_me_btn.clicked.connect(self.handle_forget_me)

        self.add_folder_btn.clicked.connect(self.handle_add_folder)

        # self.treeWidget.itemExpanded.connect(self.save_folder_state)
        # self.treeWidget.itemCollapsed.connect(self.save_folder_state)
        self.fill_in_folder_chooser()

    def fill_in_folder_chooser(self):

        folders = get_user_folders(self.user_id)
        # if not folders:
        #     add_folder("general", self.user_id, 0)

        folders = get_user_folders(self.user_id)

        for elem in folders:
            self.folder_chooser.addItem(elem[0])

    def save_folder_state(self, item):
        table_name = item.text(0)

        is_open = item.isExpanded()

        self.settings.setValue(f"login/table/{table_name}", is_open)

    def open_folder(self):
        pass

    def handle_add_folder(self):
        text = self.folder_name_input.text().strip()

        pos = generate_new_folder_index(self.user_id)

        # add_folder(text, self.user_id, pos)
        self.to_fill_tree()
        self.fill_in_folder_chooser()

    def handle_forget_me(self):
        log.info("Send to executor function")
        print(state.get_user_id())
        forget_user(state.get_user_id())

    def clear_tree(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["Word", "Translation", "Word progress", "Last review", "Action"])

        header = self.treeView.header()

        self.treeView.setColumnWidth(3, 200)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        # Например, растянуть первую колонку (Word), а остальные сделать по содержимому:

    def to_fill_tree(self):
        self.clear_tree()

        words = get_all_user_words(self.user_id)
        log.info(f"Got user's words: {words}")
        if words:

            folders = get_user_folders(self.user_id)

            user_folders = {}

            for folder in folders:
                folder_name = folder[0]

                folder_id = get_folder_id(folder_name, self.user_id)

                folder_object = QStandardItem(folder_name)

                self.model.invisibleRootItem().appendRow(folder_object)

                folder_idx = self.model.index(folder_object.row(), 4)

                user_folders[folder_name] = folder_object

                # OPTIONS DELETE/CLEAR
                del_folder_btn = QPushButton('Delete folder')
                del_folder_btn.clicked.connect(
                    lambda checked, fid=folder_id: self.handle_delete_folder(fid))

                self.treeView.setIndexWidget(folder_idx, del_folder_btn)

            for word in words:
                table_id = word.folder_id
                word_text = word.word
                word_id = word.id

                table_name = get_folder_name(table_id)

                if table_name in user_folders:
                    parent_item = user_folders[table_name]

                    # self.settings.setValue("login/table_id ", table_id)

                    child_text = QStandardItem(word_text)

                    child_trans = QStandardItem(word.translation)
                    child_progress = QStandardItem(str(word.progress))
                    child_lr = QStandardItem(str(word.last_review))

                    child_btn_object = QStandardItem()

                    parent_item.appendRow([child_text, child_trans, child_progress, child_lr, child_btn_object])


                    word_idx = self.model.index(child_btn_object.row(), 4, parent_item.index())

                    del_word_btn = QPushButton('Delete word')
                    del_word_btn.clicked.connect(
                        lambda checked, wid=word_id: self.handle_delete_word(wid))

                    self.treeView.setIndexWidget(word_idx, del_word_btn)

                else:
                    log.error(f"Word {word_text} hasn't found it's folder")

    #
    # def on_item_expanded(self, index):
    #     item = self.model.itemFromIndex(index)
    #     # plug
    #     if item.rowCount() == 1 and item.child(0).text() == "Loading...":
    #         item.removeRow(0)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Return:
            self.search_function()

    def search_function(self):
        text = self.searchline.text().strip()
        is_it_phrase = self.is_phrasal.isChecked()
        # print(f"----------{text} {self.selected_table}")

        found_words = search_in_dictionary(text, self.selected_table, is_it_phrase)
        self.searched_words_table.clear()
        self.searched_words_table.setRowCount(len(found_words))  # Bug fixed why -1 ?
        self.searched_words_table.setColumnCount(3)
        self.searched_words_table.setHorizontalHeaderLabels(
            ['Words', "Translation", "Action"])  # Add another langs

        for row, pair in enumerate(found_words):
            word, trans, group = pair

            self.searched_words_table.setItem(row, 0, QTableWidgetItem(str(word)))
            self.searched_words_table.setItem(row, 1, QTableWidgetItem(str(trans)))

            btn = QPushButton('Add')
            btn.clicked.connect(lambda checked, r=row, g=group: self.add_word_mlist(r, g))  # Late Binding Closures
            self.searched_words_table.setCellWidget(row, 2, btn)

            # Smart column width
            header = self.searched_words_table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            header.setStretchLastSection(True)


    def handle_delete_folder(self, folder_id):
        log.info("Folder delete processing")
        del_user_folder(folder_id)
        self.to_fill_tree()



    def handle_delete_word(self, word_id: int):
        log.info("Word delete processing")
        del_user_word(word_id)
        self.to_fill_tree()

    def add_word_mlist(self, row, group_item):
        word_item = self.searched_words_table.item(row, 0).text()
        trans_item = self.searched_words_table.item(row, 1).text()

        current_folder = get_folder_id(self.folder_chooser.currentText(), self.user_id)
        print(current_folder)

        if word_item and trans_item:

            # Delegate to core: add word to user's vocabulary
            add_user_word(word_item, trans_item, self.user_id, group_item, current_folder)

            log.info(f"Added word: {word_item} из строки {row}")
            self.to_fill_tree()
        else:
            log.error(f"Word with number {row + 1} wasn't find")
