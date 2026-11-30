"""Databázové testy publikací přes učitelovy CRUD funkce."""

import datetime
import json
import uuid
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from src.DBDefinitions import (
    AuthorshipModel,
    AuthorModel,
    BaseDBModel,
    ComposeConnectionString,
    JournalModel,
    PublicationModel,
    PublicationTypeModel,
)
from src.DBDefinitions.main import op_create, op_delete, op_get, op_list, op_update
from src.DBDefinitions.seed import init_database_data


ROOT = Path(__file__).resolve().parents[2]


@pytest_asyncio.fixture
async def publication_sessions():
    schema = "test_publications_" + uuid.uuid4().hex
    engine = create_async_engine(
        ComposeConnectionString(),
        execution_options={"schema_translate_map": {None: schema}},
    )
    created = False
    try:
        async with engine.begin() as connection:
            await connection.execute(CreateSchema(schema))
            await connection.run_sync(BaseDBModel.metadata.create_all)
        created = True
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        if created:
            async with engine.begin() as connection:
                await connection.execute(DropSchema(schema, cascade=True))
        await engine.dispose()


@pytest.mark.parametrize(
    "model, values, updated_values",
    [
        (
            PublicationTypeModel,
            {"name": "journal-article", "label": "Journal article"},
            {"label": "Research article"},
        ),
        (
            PublicationModel,
            {
                "title": "Původní název",
                "year": datetime.datetime(2024, 1, 1),
                "language": "cs",
                "abstract": "Původní abstrakt",
                "doi": "10.1234/example",
                "volume": "12",
                "issue": "3",
                "pages": "10-20",
            },
            {"title": "Nový název"},
        ),
    ],
)
async def test_create_read_update_delete(
    publication_sessions, model, values, updated_values
):
    async with publication_sessions() as session:
        created = await op_create(session, model, values)
        record_id = created["id"]
        assert isinstance(record_id, uuid.UUID)
        assert created["created"] is not None

    async with publication_sessions() as session:
        loaded = await op_get(session, model, {"id": record_id})
        for field, value in values.items():
            assert loaded[field] == value
        await op_update(session, model, {"id": record_id, **updated_values})

    async with publication_sessions() as session:
        rows = await op_list(
            session, model, {"where": {"id": {"_eq": record_id}}}
        )
        assert len(rows) == 1
        for field, value in updated_values.items():
            assert rows[0][field] == value
        assert (await op_delete(session, model, {"id": record_id}))["ok"] is True

    async with publication_sessions() as session:
        assert (await op_get(session, model, {"id": record_id}))["error"] == "not_found"


@pytest.mark.parametrize("model", [PublicationTypeModel, PublicationModel])
@pytest.mark.parametrize("operation", [op_get, op_update, op_delete])
async def test_missing_record(publication_sessions, model, operation):
    async with publication_sessions() as session:
        result = await operation(session, model, {"id": uuid.uuid4()})
        assert result["ok"] is False
        assert result["error"] == "not_found"


async def test_publication_type_tree_and_publication_relationship(publication_sessions):
    async with publication_sessions() as session:
        publication_type = await op_create(
            session,
            PublicationTypeModel,
            {
                "name": "article",
                "label": "Article",
                "children": [
                    {"name": "journal-article", "label": "Journal article"}
                ],
            },
        )
        publication = await op_create(
            session,
            PublicationModel,
            {"title": "Výzkumný článek", "publication_type_id": publication_type["id"]},
        )

    async with publication_sessions() as session:
        root = await op_get(
            session,
            PublicationTypeModel,
            {"id": publication_type["id"], "include": ["children", "publications"]},
        )
        assert len(root["children"]) == 1
        assert root["children"][0]["parent_id"] == publication_type["id"]
        assert root["publications"][0]["id"] == publication["id"]

        loaded_publication = await op_get(
            session,
            PublicationModel,
            {"id": publication["id"], "include": ["publication_type"]},
        )
        assert loaded_publication["publication_type"]["id"] == publication_type["id"]


async def test_publication_journal_and_authorship_relationships(publication_sessions):
    async with publication_sessions() as session:
        journal = await op_create(session, JournalModel, {"name": "Časopis"})
        author = await op_create(
            session,
            AuthorModel,
            {"first_name": "Jan", "last_name": "Novák", "display_name": "Jan Novák"},
        )
        publication = await op_create(
            session,
            PublicationModel,
            {"title": "Článek", "journal_id": journal["id"]},
        )
        authorship = await op_create(
            session,
            AuthorshipModel,
            {
                "publication_id": publication["id"],
                "author_id": author["id"],
                "position": 1,
                "corresponding_author": True,
            },
        )

    async with publication_sessions() as session:
        loaded = await op_get(
            session,
            PublicationModel,
            {"id": publication["id"], "include": ["journal", "authorships"]},
        )
        assert loaded["journal"]["id"] == journal["id"]
        assert loaded["authorships"][0]["id"] == authorship["id"]

        loaded_authorship = await op_get(
            session,
            AuthorshipModel,
            {"id": authorship["id"], "include": ["author", "publication"]},
        )
        assert loaded_authorship["author"]["id"] == author["id"]
        assert loaded_authorship["publication"]["id"] == publication["id"]


@pytest.mark.parametrize("field", ["publication_type_id", "journal_id"])
async def test_publication_rejects_unknown_foreign_key(publication_sessions, field):
    async with publication_sessions() as session:
        with pytest.raises(IntegrityError):
            await op_create(
                session,
                PublicationModel,
                {"title": "Článek s neplatným odkazem", field: uuid.uuid4()},
            )
        await session.rollback()
        assert await op_list(session, PublicationModel, {}) == []


async def test_deleting_publication_type_preserves_publication(publication_sessions):
    async with publication_sessions() as session:
        publication_type = await op_create(
            session,
            PublicationTypeModel,
            {"name": "conference-paper", "label": "Conference paper"},
        )
        publication = await op_create(
            session,
            PublicationModel,
            {"title": "Příspěvek", "publication_type_id": publication_type["id"]},
        )

    async with publication_sessions() as session:
        assert (
            await op_delete(
                session, PublicationTypeModel, {"id": publication_type["id"]}
            )
        )["ok"] is True
        loaded = await op_get(session, PublicationModel, {"id": publication["id"]})
        assert loaded["publication_type_id"] is None


async def test_demo_publication_import_is_repeatable(publication_sessions, monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("DEMODATA", "True")
    data = json.loads((ROOT / "systemdata.json").read_text(encoding="utf-8"))

    for _ in range(2):
        async with publication_sessions() as session:
            await init_database_data(session)

    async with publication_sessions() as session:
        publications = await op_list(
            session, PublicationModel, {"include": ["publication_type", "journal"]}
        )
        assert len(publications) == len(data["publications"]) > 0
        for publication in publications:
            assert publication["journal"]["id"] == publication["journal_id"]
            if publication["publication_type_id"] is not None:
                assert (
                    publication["publication_type"]["id"]
                    == publication["publication_type_id"]
                )

        authorships = await op_list(
            session, AuthorshipModel, {"include": ["author", "publication"]}
        )
        assert len(authorships) == len(data["authorships"])
        for authorship in authorships:
            assert authorship["publication"]["id"] == authorship["publication_id"]
            assert authorship["author"]["id"] == authorship["author_id"]


async def test_seed_reuses_publication_type_with_existing_unique_name(
    publication_sessions, monkeypatch
):
    monkeypatch.setenv("DEMODATA", "True")
    seeded_type_id = uuid.uuid4()
    existing_type_id = uuid.uuid4()
    publication_id = uuid.uuid4()
    seed_data = {
        "publicationtypes": [
            {
                "id": str(seeded_type_id),
                "name": "journal_article",
                "label": "Seed label",
            }
        ],
        "publications": [
            {
                "id": str(publication_id),
                "title": "Seeded publication",
                "publication_type_id": str(seeded_type_id),
            }
        ],
    }

    async with publication_sessions() as session:
        await op_create(
            session,
            PublicationTypeModel,
            {
                "id": existing_type_id,
                "name": "journal_article",
                "label": "Existing label",
            },
        )

    async with publication_sessions() as session:
        await init_database_data(session, get_demodata=lambda: seed_data)

    async with publication_sessions() as session:
        publication_types = await op_list(session, PublicationTypeModel, {})
        assert len(publication_types) == 1
        assert publication_types[0]["id"] == existing_type_id
        assert publication_types[0]["label"] == "Existing label"

        publication = await op_get(session, PublicationModel, {"id": publication_id})
        assert publication["publication_type_id"] == existing_type_id
