from __future__ import annotations

import os
import uuid
import datetime

from contextlib import asynccontextmanager

from sqlalchemy.exc import NoInspectionAvailable
from sqlalchemy import inspect as sa_inspect, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.sql.sqltypes import Date, DateTime

from uoishelpers.dataloaders import readJsonFile
from uoishelpers.feeders import ImportModels

from src.DBDefinitions import BaseDBModel, PublicationTypeModel
from src.DBDefinitions.Domain_Events.EventTypeModel import EventTypeModel


DEFAULT_EVENT_TYPES = (
    {
        'id': uuid.UUID('11111111-1111-1111-1111-111111111111'),
        'name': 'Událost',
        'name_en': 'Event',
    },
    {
        'id': uuid.UUID('22222222-2222-2222-2222-222222222222'),
        'name': 'Schůzka',
        'name_en': 'Meeting',
    },
)

def is_sqlalchemy_model(cls: type) -> bool:
    """Return True only for SQLAlchemy mapped model classes."""
    try:
        mapper = sa_inspect(cls, raiseerr=False)
        return mapper is not None
    except NoInspectionAvailable:
        return False
    
get_demodata = lambda :readJsonFile(jsonFileName="./systemdata.json")


def _coerce_seed_value(column, value):
    if value is None or not isinstance(value, str):
        return value

    if isinstance(column.type, DateTime):
        return datetime.datetime.fromisoformat(value)

    if isinstance(column.type, Date):
        return datetime.date.fromisoformat(value)

    return value

# convert string time to datetime object for seed data, if the column type is DateTime or Date
def normalize_seed_data(models, json_data):
    models_by_table = {
        model.__tablename__: model
        for model in models
    }
    normalized_data = dict(json_data)

    for table_name, rows in json_data.items():
        model = models_by_table.get(table_name)
        if model is None or not isinstance(rows, list):
            continue

        columns = {
            column.name: column
            for column in sa_inspect(model).columns
        }
        normalized_data[table_name] = [
            {
                key: _coerce_seed_value(columns[key], value)
                if key in columns
                else value
                for key, value in row.items()
            }
            for row in rows
        ]

    return normalized_data


async def remap_existing_publication_type_ids(session, models, json_data):
    """Keep existing publication types with matching unique names."""
    seeded_types = json_data.get(PublicationTypeModel.__tablename__, [])
    if not seeded_types:
        return

    result = await session.execute(
        select(PublicationTypeModel.id, PublicationTypeModel.name)
    )
    existing_ids_by_name = {
        name: record_id for record_id, name in result.all()
    }

    id_remap = {}
    types_to_import = []
    for seeded_type in seeded_types:
        existing_id = existing_ids_by_name.get(seeded_type.get("name"))
        if existing_id is None:
            types_to_import.append(seeded_type)
            continue

        seeded_id = seeded_type.get("id")
        if seeded_id is not None:
            id_remap[str(seeded_id)] = existing_id

    json_data[PublicationTypeModel.__tablename__] = types_to_import

    if not id_remap:
        return

    for model in models:
        table_rows = json_data.get(model.__tablename__)
        if not table_rows:
            continue

        foreign_key_columns = {
            column.name
            for column in sa_inspect(model).columns
            if any(
                foreign_key.target_fullname == "publicationtypes.id"
                for foreign_key in column.foreign_keys
            )
        }
        for row in table_rows:
            for column_name in foreign_key_columns:
                value = row.get(column_name)
                if value is not None:
                    row[column_name] = id_remap.get(str(value), value)


async def init_database_data(session: AsyncSession, get_demodata=get_demodata) -> None:
    """Idempotent seed hook for application startup.

    Keep this function small and explicit. It is called once from
    DatabaseRuntime.start(), after metadata.create_all().
    """

    Models = [
        mapper.class_
        for mapper in BaseDBModel.registry.mappers
        if is_sqlalchemy_model(mapper.class_)
    ]
    json_data = normalize_seed_data(Models, get_demodata())
    await remap_existing_publication_type_ids(session, Models, json_data)

    ModelNames = [Model.__name__ for Model in Models]

    TypeNames = [
        Model.__name__
        for Model in Models
        if Model.__name__.endswith("TypeModel")
    ]

    isDemo = os.environ.get("DEMODATA", None) in ["True", "true", True]

    ModelNamesToImport = ModelNames if isDemo else TypeNames

    print(
        f"Importing models: (isDemo = {isDemo})\n{ModelNamesToImport}",
        flush=True,
    )

    ModelsToImport = [
        Model
        for Model in Models
        if Model.__name__ in ModelNamesToImport
        and is_sqlalchemy_model(Model)
        and hasattr(Model, "__tablename__")
    ]
    # Nejdřív importujeme typy a časopisy, potom publikace a autorství.
    table_order = {
        table.name: index
        for index, table in enumerate(BaseDBModel.metadata.sorted_tables)
    }
    ModelsToImport.sort(key=lambda model: table_order[model.__tablename__])
    table_names = [Model.__tablename__ for Model in ModelsToImport]
    modelIndex = dict((DBModel.__tablename__, DBModel) for DBModel in ModelsToImport)
    print(f"Models to import: {ModelsToImport}\nTable names: {table_names}\nModel index: {modelIndex}", flush=True)

    session_factory = async_sessionmaker(
        bind=session.bind,
        expire_on_commit=False,
        class_=AsyncSession,
    )

    @asynccontextmanager
    async def session_maker():
        async with session_factory() as import_session:
            yield import_session

    await ImportModels(session_maker, ModelsToImport, json_data)

    print("Data initialized", flush=True)
