import os
from itertools import chain

from PySide6.QtGui import QStandardItem, QStandardItemModel, QShortcut, QKeySequence
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QApplication, QMainWindow, QDialog, QHeaderView, \
    QTableWidgetItem, QPushButton, \
    QAbstractItemView
from PySide6.QtCore import Qt, QSettings, QModelIndex
from core.search import search_in_dictionary
from core.session import state, UserSession
from core.word_operations import (
    add_user_word,
    get_all_user_words,
    add_folder,
    generate_new_folder_index,
    get_user_folders,
    get_folder_id,
    get_folder_name,
    del_user_word,
    del_user_folder,
    get_all_user_folder_words_id,
    get_word_bare_and_translation,
)
from core.identification import forget_user

from config.logger_config import log

basedir = os.path.dirname(__file__)


class Title:
    def __init__(self):
        self.settings = QSettings()

        self.user_id = state.get_user_id()
        log.info(f"Got user_id: {self.user_id}")

        loader = QUiLoader()

        self.ui = loader.load("ui/ui_design/title1.ui", None)
        self.ui.setWindowTitle("MainWindow Title")
        self.ui.show()

        self.searched_words_table = self.ui.searched_words_table
        self.searchline = self.ui.searchline
        self.stackedWidget = self.ui.stackedWidget
        self.folder_chooser = self.ui.folder_chooser
        self.search_switcher = self.ui.search_switcher
        self.main_switcher = self.ui.main_switcher
        self.options_switcher = self.ui.options_switcher
        self.search_button = self.ui.search_button
        self.is_phrasal = self.ui.is_phrasal
        self.treeView = self.ui.treeView

        self.ui.search_switcher.clicked.connect(
            lambda: self.stackedWidget.setCurrentIndex(0)
        )
        self.ui.main_switcher.clicked.connect(
            lambda: self.stackedWidget.setCurrentIndex(1)
        )
        self.ui.options_switcher.clicked.connect(
            lambda: self.stackedWidget.setCurrentIndex(2)
        )
        self.ui.search_button.clicked.connect(self.search_function)

        self.searchline.returnPressed.connect(self.search_function)

        self.selected_table = self.ui.table_chooser.currentText()

        self.ui.is_phrasal.setChecked(False)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(
            ["Word", "Translation", "Word progress", "Last review"]
        )

        self.ui.treeView.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ui.treeView.setModel(self.model)
        self.ui.treeView.allColumnsShowFocus()  # FIX
        self.treeView.setSelectionMode(self.treeView.selectionMode().MultiSelection)

        self.to_fill_tree()
        # self.searchline.textChanged.connect(self.search_function)

        self.ui.searched_words_table.setSortingEnabled(
            True
        )  # Sorting with click on heading

        self.ui.forget_me_btn.clicked.connect(self.handle_forget_me)

        self.ui.add_folder_btn.clicked.connect(self.handle_add_folder)

        self.expand_manager()
        self.fill_in_folder_chooser()

        self.ui.treeView.expanded.connect(lambda idx: self.save_folder_state(idx, True))
        self.ui.treeView.collapsed.connect(
            lambda idx: self.save_folder_state(idx, False)
        )

        self.ui.learn_button.clicked.connect(self.handle_learn_words)
        self.ui.learn_button.setShortcut(QKeySequence("Return"))

    def handle_learn_words(self):

        words_to_send = list()
        indexes = self.treeView.selectedIndexes()
        print(indexes)
        word_data = set()
        folder_data = list()

        mini_list = []
        for i, index in enumerate(indexes):
            if i % 5 > 1:
                continue

            item = self.model.itemFromIndex(index)
            mini_list.append(item.text())

            if len(mini_list) == 2:
                if mini_list[1]:
                    word_data.add(tuple(mini_list.copy()))

                else:
                    folder_data.append(mini_list.copy())
                mini_list.clear()
        print(word_data)

        folder_words = set(
            chain.from_iterable(
                map(
                    lambda x: [get_word_bare_and_translation(elem[0]) for elem in x],

                    map(
                        lambda x: get_all_user_folder_words_id(
                            get_folder_id(x[0], self.user_id)
                        ),
                        folder_data
                    )

                )
            )
        )
        all_word_data = folder_words | word_data
        print(f"all_word_data: {all_word_data}") # TO DELLETE


    def expand_manager(self):

        for row in range(self.model.rowCount()):
            item = self.model.item(row, 0)
            if item:
                table_name = item.text()
                is_expanded = self.settings.value(
                    f"login/table/{table_name}",
                    False,
                    type=bool
                )
                if is_expanded:
                    self.ui.treeView.expand(item.index())

    def fill_in_folder_chooser(self):
        folders = get_user_folders(self.user_id)
        if not folders:
            log.info("No folders found, creating 'general'")
            pos = generate_new_folder_index(self.user_id)
            add_folder("general", self.user_id, pos)
            folders = get_user_folders(self.user_id)

        self.folder_chooser.clear()
        for elem in folders:
            self.folder_chooser.addItem(elem[0])

    def save_folder_state(self, item, is_expanded: bool):
        # print(type(item))
        # print(item.parent())
        # print(item.model())
        if item.isValid():
            table_name = item.data()

            self.settings.setValue(f"login/table/{table_name}", is_expanded)

            log.info("Table state was modified")
        else:
            log.error("Error with index of tableView")

    def open_folder(self):
        pass

    def handle_add_folder(self):
        text = self.ui.folder_name_input.text().strip()

        if not text:
            log.error("Folder name is empty")
            return

        pos = generate_new_folder_index(self.user_id)

        add_folder(text, self.user_id, pos)

        self.to_fill_tree()
        self.fill_in_folder_chooser()

    def handle_forget_me(self):
        log.info("Send to executor function")
        # print(state.get_user_id())
        forget_user(state.get_user_id())

    def clear_tree(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(
            ["Word", "Translation", "Word progress", "Last review", "Action"]
        )

        header = self.ui.treeView.header()

        self.ui.treeView.setColumnWidth(3, 200)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        # Например, растянуть первую колонку (Word), а остальные сделать по содержимому:

    def to_fill_tree(self):
        self.clear_tree()

        folders = get_user_folders(self.user_id)
        if not folders:
            log.info("No folders found, creating 'general'")
            pos = generate_new_folder_index(self.user_id)
            add_folder("general", self.user_id, pos)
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
                lambda checked, fid=folder_id: self.handle_delete_folder(fid)
            )

            self.ui.treeView.setIndexWidget(folder_idx, del_folder_btn)

        words = get_all_user_words(self.user_id)
        log.info(f"Got user's words: {words}")

        if words:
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

                    parent_item.appendRow(
                        [child_text, child_trans, child_progress, child_lr,
                         child_btn_object]
                    )

                    word_idx = self.model.index(
                        child_btn_object.row(),
                        4,
                        parent_item.index()
                    )

                    del_word_btn = QPushButton('Delete word')
                    del_word_btn.clicked.connect(
                        lambda checked, wid=word_id: self.handle_delete_word(wid)
                    )

                    self.ui.treeView.setIndexWidget(word_idx, del_word_btn)

                else:
                    log.error(f"Word {word_text} hasn't found it's folder")

    #
    # def on_item_expanded(self, index):
    #     item = self.model.itemFromIndex(index)
    #     # plug
    #     if item.rowCount() == 1 and item.child(0).text() == "Loading...":
    #         item.removeRow(0)

    def search_function(self):
        text = self.searchline.text().strip()
        is_it_phrase = self.is_phrasal.isChecked()
        # print(f"----------{text} {self.selected_table}")

        found_words = search_in_dictionary(text, self.selected_table, is_it_phrase)
        self.searched_words_table.clear()
        self.searched_words_table.setRowCount(len(found_words))  # Bug fixed why -1 ?
        self.searched_words_table.setColumnCount(3)
        self.searched_words_table.setHorizontalHeaderLabels(
            ['Words', "Translation", "Action"]
        )  # Add another langs

        for row, pair in enumerate(found_words):
            word, trans, group = pair

            self.searched_words_table.setItem(row, 0, QTableWidgetItem(str(word)))
            self.searched_words_table.setItem(row, 1, QTableWidgetItem(str(trans)))

            btn = QPushButton('Add')
            btn.clicked.connect(
                lambda checked, r=row, g=group: self.add_word_mlist(r, g)
            )  # Late Binding Closures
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
            add_user_word(
                word_item,
                trans_item,
                self.user_id,
                group_item,
                current_folder
            )

            log.info(f"Added word: {word_item} из строки {row}")
            self.to_fill_tree()
        else:
            log.error(f"Word with number {row + 1} wasn't find")
