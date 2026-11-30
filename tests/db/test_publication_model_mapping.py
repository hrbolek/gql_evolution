from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import configure_mappers

from src.DBDefinitions import (
    AuthorshipModel,
    AuthorModel,
    PublicationModel,
    PublicationTypeModel,
    JournalModel,
    _upgrade_publication_types,
)


def test_publication_models_have_valid_mappings():
    configure_mappers()

    publication_type_id = inspect(PublicationModel).columns["publication_type_id"]
    assert {fk.target_fullname for fk in publication_type_id.foreign_keys} == {
        "publicationtypes.id"
    }
    publication_relationships = inspect(PublicationModel).relationships
    assert {fk.target_fullname for fk in inspect(PublicationModel).columns["journal_id"].foreign_keys} == {
        "journals.id"
    }
    assert publication_relationships["journal"].mapper.class_ is JournalModel
    assert inspect(JournalModel).relationships["publications"].mapper.class_ is PublicationModel
    assert (
        publication_relationships["publication_type"].mapper.class_
        is PublicationTypeModel
    )
    assert publication_relationships["authorships"].mapper.class_ is AuthorshipModel
    assert inspect(AuthorModel).relationships["authorships"].mapper.class_ is AuthorshipModel

    authorship_columns = inspect(AuthorshipModel).columns
    assert {
        fk.target_fullname
        for fk in authorship_columns["publication_id"].foreign_keys
    } == {"publications.id"}
    assert {
        fk.target_fullname
        for fk in authorship_columns["author_id"].foreign_keys
    } == {
        "authors.id"
    }
    assert authorship_columns["corresponding_author"].type.python_type is bool


def test_publication_type_keeps_required_fields_keyword_only():
    publication_type = PublicationTypeModel(
        name="journal-article",
        label="Journal article",
    )

    assert publication_type.name == "journal-article"
    assert publication_type.label == "Journal article"


def test_publication_types_have_a_self_referential_tree_mapping():
    configure_mappers()

    publication_type_mapper = inspect(PublicationTypeModel)
    parent_id = publication_type_mapper.columns["parent_id"]
    assert {fk.target_fullname for fk in parent_id.foreign_keys} == {
        "publicationtypes.id"
    }

    relationships = publication_type_mapper.relationships
    assert relationships["parent"].mapper.class_ is PublicationTypeModel
    assert relationships["children"].mapper.class_ is PublicationTypeModel
    assert relationships["parent"].uselist is False
    assert relationships["children"].uselist is True

    parent = PublicationTypeModel(name="article", label="Article")
    child = PublicationTypeModel(name="journal-article", label="Journal article")
    child.parent = parent

    assert child.parent is parent
    assert parent.children == [child]


def test_existing_publication_type_table_gets_path_column_and_index():
    engine = create_engine("sqlite:///:memory:")
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE publicationtypes (id VARCHAR PRIMARY KEY)"
            )

            _upgrade_publication_types(connection)
            _upgrade_publication_types(connection)

            inspector = inspect(connection)
            column_names = {
                column["name"]
                for column in inspector.get_columns("publicationtypes")
            }
            index_names = {
                index["name"]
                for index in inspector.get_indexes("publicationtypes")
            }
            foreign_keys = inspector.get_foreign_keys("publicationtypes")

        assert "path" in column_names
        assert "parent_id" in column_names
        assert "ix_publicationtypes_path" in index_names
        assert "ix_publicationtypes_parent_id" in index_names
        assert any(
            foreign_key["constrained_columns"] == ["parent_id"]
            and foreign_key["referred_table"] == "publicationtypes"
            and foreign_key["referred_columns"] == ["id"]
            for foreign_key in foreign_keys
        )
    finally:
        engine.dispose()
