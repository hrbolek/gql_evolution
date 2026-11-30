import sqlalchemy

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine

from .BaseModel import BaseDBModel, IDType, UUIDColumn, UUIDFKey
from .Domain_Events import EventModel, EventInvitationModel, EventTypeModel
from .Publications import AuthorModel, PublicationModel, AuthorshipModel, PublicationTypeModel
from .Publications import JournalModel, JournalTypeModel


def _upgrade_publication_types(connection):
    """Apply additive schema changes for older publication type tables."""
    inspector = sqlalchemy.inspect(connection)
    if "publicationtypes" not in inspector.get_table_names():
        return

    columns = {
        column["name"]: column
        for column in inspector.get_columns("publicationtypes")
    }
    if "path" not in columns:
        connection.execute(
            sqlalchemy.text(
                "ALTER TABLE publicationtypes ADD COLUMN path VARCHAR"
            )
        )

    if "parent_id" not in columns:
        id_type = columns["id"]["type"].compile(dialect=connection.dialect)
        connection.execute(
            sqlalchemy.text(
                "ALTER TABLE publicationtypes "
                f"ADD COLUMN parent_id {id_type} "
                "REFERENCES publicationtypes (id)"
            )
        )

    foreign_keys = inspector.get_foreign_keys("publicationtypes")
    has_parent_foreign_key = any(
        foreign_key["constrained_columns"] == ["parent_id"]
        and foreign_key["referred_table"] == "publicationtypes"
        and foreign_key["referred_columns"] == ["id"]
        for foreign_key in foreign_keys
    )
    if not has_parent_foreign_key and connection.dialect.name == "postgresql":
        connection.execute(
            sqlalchemy.text(
                "ALTER TABLE publicationtypes "
                "ADD CONSTRAINT fk_publicationtypes_parent_id "
                "FOREIGN KEY (parent_id) REFERENCES publicationtypes (id)"
            )
        )

    connection.execute(
        sqlalchemy.text(
            "CREATE INDEX IF NOT EXISTS ix_publicationtypes_path "
            "ON publicationtypes (path)"
        )
    )
    connection.execute(
        sqlalchemy.text(
            "CREATE INDEX IF NOT EXISTS ix_publicationtypes_parent_id "
            "ON publicationtypes (parent_id)"
        )
    )


async def startEngine(connectionstring, makeDrop=False, makeUp=True):
    """Provede nezbytne ukony a vrati asynchronni SessionMaker"""

    from sqlalchemy.ext.asyncio import (
        async_scoped_session,
        async_sessionmaker,
    )
    from asyncio import current_task

    asyncEngine = create_async_engine(connectionstring, pool_pre_ping=True)

 
    async with asyncEngine.begin() as conn:
        if makeDrop:
            await conn.run_sync(BaseDBModel.metadata.drop_all)
            print("BaseDBModel.metadata.drop_all finished")
        if makeUp:
            try:
                await conn.run_sync(BaseDBModel.metadata.create_all)
                print("BaseDBModel.metadata.create_all finished")
                await conn.run_sync(_upgrade_publication_types)
            except sqlalchemy.exc.NoReferencedTableError as e:
                print(e)
                print("Unable automaticaly create tables")
                return None

    # async_sessionMaker = sessionmaker(
    #     asyncEngine, expire_on_commit=False, class_=AsyncSession
    # )

    async_session_factory = async_sessionmaker(
        asyncEngine,
        expire_on_commit=False,
        class_=AsyncSession
    )

    async_sessionMaker = async_scoped_session(
        async_session_factory,
        scopefunc=current_task,
    )

    return async_sessionMaker

import os

def ComposeConnectionString():
    """Odvozuje connectionString z promennych prostredi (nebo z Docker Envs, coz je fakticky totez).
    Lze predelat na napr. konfiguracni file.
    """
    user = os.environ.get("POSTGRES_USER", "postgres")
    password = os.environ.get("POSTGRES_PASSWORD", "example")
    database = os.environ.get("POSTGRES_DB", "data")
    hostWithPort = os.environ.get("POSTGRES_HOST", "localhost:5432")

    driver = "postgresql+asyncpg"  # "postgresql+psycopg2"
    connectionstring = f"{driver}://{user}:{password}@{hostWithPort}/{database}"
    connectionstring = os.environ.get("CONNECTION_STRING", connectionstring)

    return connectionstring



__all__ = [
    'BaseDBModel', 'IDType', 'UUIDColumn', 'UUIDFKey',
    'EventModel', 'EventInvitationModel', 'EventTypeModel',
    'startEngine', 'ComposeConnectionString',
    'AuthorModel', 'PublicationModel', 'AuthorshipModel', 'PublicationTypeModel',
    'JournalModel', 'JournalTypeModel',
]
