import os
from pathlib import Path
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

class Base(DeclarativeBase):
    pass

default_path = Path(__file__).resolve().parents[1] / 'hireguard.db'
engine = create_engine(os.getenv('DATABASE_URL', f'sqlite:///{default_path.as_posix()}'), connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(bind=engine)

def get_session():
    ensure_dev_schema()
    with SessionLocal() as session:
        yield session

def ensure_dev_schema():
    """Create new development columns for an existing SQLite file."""
    Base.metadata.create_all(engine)
    if engine.url.get_backend_name() != 'sqlite':
        return
    columns = {column['name'] for column in inspect(engine).get_columns('investigations')}
    additions = {'archived':'BOOLEAN NOT NULL DEFAULT 0', 'detectors': "JSON DEFAULT '{}'", 'revision':'INTEGER NOT NULL DEFAULT 1',
                 'evidence_version':'INTEGER NOT NULL DEFAULT 1', 'run_history':"JSON NOT NULL DEFAULT '[]'"}
    with engine.begin() as connection:
        for column, definition in additions.items():
            if column not in columns:
                connection.execute(text(f'ALTER TABLE investigations ADD COLUMN {column} {definition}'))
