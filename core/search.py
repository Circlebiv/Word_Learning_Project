
import re
import sqlite3
from pathlib import Path

from config.logger_config import log


def search_in_dictionary(words, table, is_phrasal):
    log.info(f"Получена строка для поиска: '{words}'")
    base_dir = Path(__file__).resolve().parent.parent
    db_path = base_dir / "databases" / "russian_dictionary.db"



    ru = False
    en = False

    if re.match(r'^[a-zA-Z\s\-\']+$', ' '.join(words)):  # All en letters
        en = True

    if re.search(r'[а-яА-ЯёЁ]', ' '.join(words)):  # Only one ru letter
        ru = True

    if ru:
        wtf_search = ('bare', 'translations_en')
    else:
        wtf_search = ('translations_en', 'bare')

    if not db_path.exists():
        log.error(f"Файл базы данных не найден по пути: {db_path}")
        return list()

    words = [w.strip() for w in words.lower().replace('.', '').split(',')]
    con = sqlite3.connect(db_path)
    result = list()

    cur = con.cursor()
    for word in words:
        if table == 'All':
            searched = cur.execute \
                (f"""SELECT * FROM (
                                        SELECT {wtf_search[0]}, {wtf_search[1]}, 'noun' AS source_table FROM nouns
                                        UNION ALL
                                        SELECT {wtf_search[0]}, {wtf_search[1]}, 'verb' AS source_table FROM verbs
                                        UNION ALL
                                        SELECT {wtf_search[0]}, {wtf_search[1]}, 'others' AS source_table FROM others
                                        UNION ALL
                                        SELECT {wtf_search[0]}, {wtf_search[1]}, 'adjectives' AS source_table FROM adjectives
                                        ) 
                                        WHERE {wtf_search[0]} LIKE ?

                                                """, (f'%{word}%',
            )).fetchall()
        else:
            searched = cur.execute \
                (f"""SELECT {wtf_search[0]}, {wtf_search[1]}
                                        FROM {table}
                                        WHERE {wtf_search[0]} LIKE ?
                                        """ ,(f'%{word}%',
            )).fetchall()
        if searched:
            log.info(
                f"Для слова '{word}' найдено совпадений в БД: {len(searched)}"
            )
        else:
            log.warning(
                f"Для слова '{word}' ничего не найдено в базе данных."
            )

        result.append(searched)
        print(f"-----------{result}")
    con.close()
    log.debug("DB connection closed")
    flattened = list()
    if ru:
        for word_and_translation in result:  # [('человек', 'person, people; man'), ... ]
            for meaning in word_and_translation:
                for elem in meaning[1].replace(";", ",").split(","):
                    elem = elem.strip()
                    if elem and meaning[0].strip() and \
                            ((is_phrasal and elem.count(" ") == 0) or not is_phrasal):
                        flattened.append((elem, meaning[0].strip(), meaning[-1]))
    elif en:
        print(result)
        for word_and_translation in result:
            # print(word_and_translation)
            for meaning in word_and_translation:
                # print(meaning)  # CLEAN PRINTS
                # print("------", meaning[0])
                for elem in meaning[0].replace(";", ",").split(","):
                    elem = elem.strip()
                    if elem and meaning[1].strip() and any(
                            word.casefold() in elem.casefold() for word in words
                    ):
                        if (is_phrasal and (elem.count(" ") != 0 or elem.count(
                                "-"
                        ) != 0)) or not is_phrasal:
                            flattened.append((elem, meaning[1].strip(), meaning[-1]))

    search_index = 1 if ru else 0
    search_words = [word.casefold() for word in words]

    def sort_key(item):
        searched_word = item[search_index].strip().lower()
        exact = searched_word in search_words
        starts_with = any(searched_word.startswith(word) for word in search_words)
        return (not exact, not starts_with, len(searched_word))

    # Empty delter
    flattened = [item for item in flattened if item[0].strip() and item[1].strip()]
    flattened = sorted(flattened, key=sort_key)

    #
    # print(flattened)

    log.info(f"Success result list (всего {len(flattened)}):")

    # for elem in flattened:
    #     logger.info(f"Выбрано: {elem}")

    return flattened

# print(search_in_dictionary('человек', 'All'))

# print(search_in_dictionary('man', 'All'))

