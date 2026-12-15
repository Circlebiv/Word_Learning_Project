import os
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import String, create_engine, URL, ForeignKey, select, exists, DateTime, func, UniqueConstraint, delete
from sqlalchemy.orm import mapped_column, Mapped, DeclarativeBase, Session

from pathlib import Path

from config.logger_config import log

base_dir = Path(__file__).resolve().parent.parent

DB_PATH = base_dir / "databases" / "russian_dictionary.db"

load_dotenv()

IS_CLEAN_FOLDER_ON_DEL_BTN = 1
SORTING = 0  # if by position
# SORTING = 1 if by date

conn_params = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "admin"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "my_database"),
}

url = URL.create(
    drivername="mysql+pymysql",
    username=conn_params["user"],
    password=conn_params["password"],
    host=conn_params["host"],
    database=conn_params["database"],
    query={"charset": "utf8mb4"},
)

engine = create_engine(url, echo=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    registration_date: Mapped[datetime] = mapped_column(default=datetime.now)
    nickname: Mapped[str] = mapped_column(String(255))


class Folders(Base):
    __tablename__ = "folders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    folder_name: Mapped[str] = mapped_column(String(255), unique=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
    position: Mapped[int] = mapped_column()

    __table_args__ = (
        UniqueConstraint('user_id', 'folder_name', name='uq_folders_user_name'),
    )


def get_folder_id(name: str, user_id: int) -> int | None:
    with Session(engine) as session:
        stmt = select(Folders.id).where(
            Folders.folder_name == name,
            Folders.user_id == user_id
        )

        folder_id = session.execute(stmt).scalar()
        if folder_id:
            log.info("folder_id has sent")
            return folder_id

        log.error("Folder with such name hasn't found")
        return None


def get_folder_name(folder_id):
    with Session(engine) as session:
        stmt = select(Folders.folder_name).where(
            Folders.id == folder_id,
        )

        folder_name = session.execute(stmt).scalar()
        if folder_name:
            log.info("folder_name has sent")
            return folder_name

        log.error("Folder with such name hasn't found")
        return None


def get_folder_position(folder_id):
    with Session(engine) as session:
        stmt = select(Folders.position).where(
            Folders.id == folder_id,
        )

        folder_pos = session.execute(stmt).scalar()
        if folder_pos:
            log.info("folder_pos has sent")
            return folder_pos

        log.error("Folder with such name hasn't found")
        return None


def generate_new_folder_index(user_id):
    with Session(engine) as session:
        stmt = select(Folders.position).where(
            Folders.user_id == user_id,
        )
        folder_indexes = session.execute(stmt).scalars().all()

        if folder_indexes:
            return max(folder_indexes) + 1
        return 0


def add_folder(folder_name, user_id, position):
    # Checking if word were added
    # UPGRADE_SETTINGS: IF TRIGGER CANCEL FOLDER'S WORDS
    with Session(engine) as session:
        stmt = select(exists().where(
            Folders.user_id == user_id,
            Folders.folder_name == folder_name
        ))

        is_folder_exist = session.execute(stmt).scalar()

        if is_folder_exist:
            log.info(f"Folder {folder_name} already added to user: {user_id}")
            return

        new_string = Folders(
            folder_name=folder_name,
            user_id=user_id,
            position=position

        )

        session.add(new_string)
        session.commit()


def get_user_folders(user_id):
    with Session(engine) as session:
        stmt = select(Folders.folder_name, Folders.created_at, Folders.position).where(
            Folders.user_id == user_id,
        )
    user_folders = session.execute(stmt).all()
    # ADD SORTING
    if SORTING == 0:
        user_folders = sorted(user_folders, key=lambda x: x[2])
    else:
        user_folders = sorted(user_folders, key=lambda x: x[1])

    return user_folders

def get_all_user_folder_words_id(folder_id: int):
    with Session(engine) as session:
        stmt = select(LearnedWords.id).where(
            LearnedWords.folder_id == folder_id,
        )

    user_folder_words = session.execute(stmt).all()
    return user_folder_words

def get_word_bare_and_translation(word_id: int):
    with Session(engine) as session:
        stmt = select(LearnedWords.word, LearnedWords.translation).where(
            LearnedWords.id == word_id
        )
        row = session.execute(stmt).first()

        if row:
            return row.word, row.translation

        return None


class LearnedWords(Base):
    __tablename__ = "learned_words"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    folder_id: Mapped[int] = mapped_column(ForeignKey("folders.id"))
    word: Mapped[str] = mapped_column(String(255))
    translation: Mapped[str] = mapped_column(String(255))
    group_name: Mapped[str] = mapped_column(String(255))

    progress: Mapped[int] = mapped_column(default=0)
    last_review: Mapped[datetime] = mapped_column(default=datetime.now)
    is_learned: Mapped[bool] = mapped_column(default=False)

    def __repr__(self) -> str:
        return (
            f"LearnedWords(id={self.id!r}, word={self.word!r}, translation={self.translation!r}, progress={self.progress!r})")


Base.metadata.create_all(engine)


def get_nickname(login):
    with Session(engine) as session:
        stmt = select(User.nickname).where(
            User.login == login,
        )
        nickname = session.execute(stmt).scalar()

        return nickname


def get_all_user_words(user_id):
    with Session(engine) as session:
        stmt = select(LearnedWords).where(
            LearnedWords.user_id == user_id,
        )

        user_words = session.execute(stmt).scalars().all()
        return user_words


def del_user_word(word_id):
    with Session(engine) as session:
        # Checking if word were added
        # UPGRADE_SETTINGS: IF TRIGGER CANCEL WORD'S PROGRESS
        stmt = delete(LearnedWords).where(
            LearnedWords.id == word_id,
        )

        session.execute(stmt)
        session.commit()


def del_user_folder(folder_id):
    with Session(engine) as session:

        stmt = select(LearnedWords).where(
            LearnedWords.folder_id == folder_id,

        )
        words_in_folder = session.execute(stmt).scalars().all()
        if words_in_folder:
            for word_object in words_in_folder:
                del_user_word(word_object.id)

    if IS_CLEAN_FOLDER_ON_DEL_BTN == 1:
        with Session(engine) as session:
            stmt = delete(Folders).where(
                Folders.id == folder_id,
            )
            session.execute(stmt)
            session.commit()


def add_user_word(word, trans, user_id, group, folder):
    with Session(engine) as session:
        # Checking if word were added
        # UPGRADE_SETTINGS: IF TRIGGER CANCEL WORD'S PROGRESS
        stmt = select(LearnedWords).where(
            LearnedWords.word == word,
            LearnedWords.user_id == user_id,
            LearnedWords.folder_id == folder,
            LearnedWords.translation == trans,
            LearnedWords.group_name == group
        )

        existing_word = session.execute(stmt).scalar_one_or_none()

        if existing_word:
            log.info(f"Word '{word}' already added to user: {user_id} in group: '{folder}'")
            return

        new_string = LearnedWords(
            word=word,
            translation=trans,
            group_name=group,
            folder_id=folder,
            user_id=user_id

        )

        session.add(new_string)
        session.commit()
