"""Čtení a úprava časopisů a jejich typů přes veřejné GraphQL schéma."""

import datetime
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.DBDefinitions import BaseDBModel, JournalModel, JournalTypeModel
from src.GraphTypeDefinitions.GraphQLContext import GraphQLContext
from tests.support.asserts import assert_typename_with_error, assert_update

USER_ID = uuid.uuid4()
LASTCHANGE = datetime.datetime(2026, 1, 1)

JOURNAL_UPDATE = """
mutation($input: JournalUpdateGQLModel!) {
  result: journalUpdate(journal: $input) {
    __typename
    ... on JournalGQLModel { id name shortName journalTypeId lastchange changedbyId }
    ... on JournalGQLModelUpdateError { msg code location input Entity { id name } }
  }
}"""

JOURNAL_TYPE_UPDATE = """
mutation($input: JournalTypeUpdateGQLModel!) {
  result: journalTypeUpdate(journalType: $input) {
    __typename
    ... on JournalTypeGQLModel { id name label lastchange changedbyId }
    ... on JournalTypeGQLModelUpdateError { msg code location input Entity { id name } }
  }
}"""


@pytest_asyncio.fixture
async def sessions():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(BaseDBModel.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest_asyncio.fixture
async def data(sessions):
    """Kořenový typ, jeho podtyp a časopis zařazený do podtypu."""
    ids = {"root": uuid.uuid4(), "child": uuid.uuid4(), "journal": uuid.uuid4()}
    async with sessions.begin() as session:
        session.add(JournalTypeModel(id=ids["root"], name="scientific", label="Vědecký", lastchange=LASTCHANGE))
        session.add(JournalTypeModel(id=ids["child"], name="technical", label="Technický", parent_id=ids["root"], lastchange=LASTCHANGE))
        session.add(JournalModel(id=ids["journal"], name="IEEE Access", short_name="IEEE", journal_type_id=ids["child"], lastchange=LASTCHANGE))
    return {key: str(value) for key, value in ids.items()}


@pytest.fixture
def execute(sessions, ExplicitSchema, WhoAmIExtensionOverride):
    async def run(query, role="administrátor", **variables):
        WhoAmIExtensionOverride.set_user({"id": str(USER_ID), "roles": [{"roletype": {"name": role}}]})
        result = await ExplicitSchema.execute(
            query,
            variable_values=variables,
            context_value=GraphQLContext(request=None, session_maker_factory=lambda: sessions),
        )
        return {"data": result.data, "errors": result.errors}

    return run


async def test_read_journal_with_type(execute, data):
    result = await execute(
        "query($id: UUID!) { journalById(id: $id) { name shortName journalType { name parent { name parent { id } } } } }",
        id=data["journal"],
    )
    assert result["errors"] is None
    assert result["data"]["journalById"] == {
        "name": "IEEE Access",
        "shortName": "IEEE",
        "journalType": {"name": "technical", "parent": {"name": "scientific", "parent": None}},
    }


async def test_read_journal_type_tree(execute, data):
    result = await execute(
        "query($id: UUID!) { journalTypeById(id: $id) { name children { name journals { name } } } }",
        id=data["root"],
    )
    assert result["errors"] is None
    assert result["data"]["journalTypeById"] == {
        "name": "scientific",
        "children": [{"name": "technical", "journals": [{"name": "IEEE Access"}]}],
    }


async def test_pages_are_filtered(execute, data):
    result = await execute("""{
      found: journalPage(where: {name: {_eq: "IEEE Access"}}) { id }
      missing: journalPage(where: {name: {_eq: "Nature"}}) { id }
      types: journalTypePage(where: {label: {_eq: "Vědecký"}}) { id }
    }""")
    assert result["errors"] is None
    assert result["data"] == {
        "found": [{"id": data["journal"]}],
        "missing": [],
        "types": [{"id": data["root"]}],
    }


@pytest.mark.parametrize("mutation, key, model, untouched", [
    (JOURNAL_UPDATE, "journal", JournalModel, "short_name"),
    (JOURNAL_TYPE_UPDATE, "root", JournalTypeModel, "label"),
])
class TestUpdate:
    async def stored(self, sessions, model, id):
        async with sessions() as session:
            return await session.get(model, uuid.UUID(id))

    async def test_changes_only_sent_fields(self, execute, sessions, data, mutation, key, model, untouched):
        before = await self.stored(sessions, model, data[key])
        result = await execute(mutation, input={"id": data[key], "lastchange": LASTCHANGE.isoformat(), "name": "Nový název"})
        updated = assert_update(result)
        assert updated["name"] == "Nový název"
        assert updated["changedbyId"] == str(USER_ID)
        assert updated["lastchange"] != LASTCHANGE.isoformat()

        row = await self.stored(sessions, model, data[key])
        assert row.name == "Nový název"
        assert getattr(row, untouched) == getattr(before, untouched) is not None

    @pytest.mark.parametrize("changes, role, message", [
        ({"lastchange": "2020-01-01T00:00:00"}, "administrátor", "outdated"),
        ({"id": str(uuid.uuid4())}, "administrátor", "not found"),
        ({}, "děkan", "not authorized"),
    ])
    async def test_failure_returns_typed_error(self, execute, sessions, data, mutation, key, model, untouched, changes, role, message):
        before = await self.stored(sessions, model, data[key])
        payload = {"id": data[key], "lastchange": LASTCHANGE.isoformat(), "name": "Neuložit", **changes}
        error = assert_typename_with_error(await execute(mutation, role=role, input=payload))
        assert message in error["msg"]
        assert uuid.UUID(error["code"])
        assert (await self.stored(sessions, model, data[key])).name == before.name


async def test_update_changes_journal_type(execute, data):
    result = await execute(JOURNAL_UPDATE, input={"id": data["journal"], "lastchange": LASTCHANGE.isoformat(), "journalTypeId": data["root"]})
    assert assert_update(result)["journalTypeId"] == data["root"]
