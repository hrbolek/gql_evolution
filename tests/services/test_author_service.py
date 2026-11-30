import uuid

import pytest

from src.ServiceDefinitions.BaseService import ServiceExceptionWithCode
from src.ServiceDefinitions.Publications import AuthorService
from src.ServiceDefinitions.main import resolve_service
from tests.services.publication_service_support import publication_service_ctx


@pytest.mark.asyncio
async def test_author_service_crud_and_filter(publication_service_ctx):
    ctx = publication_service_ctx
    service = ctx.Services.AuthorService
    assert service is AuthorService
    assert resolve_service("Author") is AuthorService

    author = await service.CreateAuthor(
        ctx,
        await service.Model(
            ctx,
            first_name="Ada",
            last_name="Lovelace",
            display_name="Ada Lovelace",
            orcid="0000-0000-0000-0001",
        ),
    )
    loaded = await service.ViewAuthor(ctx, author.id)
    assert loaded.display_name == "Ada Lovelace"
    assert [
        row.id
        for row in await service.ReadPage(
            ctx, where={"last_name": {"_eq": "Lovelace"}}
        )
    ] == [author.id]

    loaded.affiliation = "Analytical Engine"
    updated = await service.UpdateAuthor(ctx, loaded)
    assert updated.affiliation == "Analytical Engine"

    await service.DeleteAuthor(ctx, updated)
    assert await service.ReadById(ctx, author.id) is None


@pytest.mark.asyncio
async def test_view_author_raises_for_missing_id(publication_service_ctx):
    with pytest.raises(ServiceExceptionWithCode) as exc_info:
        await AuthorService.ViewAuthor(publication_service_ctx, uuid.uuid4())

    assert exc_info.value.code == "author_not_found"
