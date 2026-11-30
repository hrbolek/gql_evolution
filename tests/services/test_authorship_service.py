import uuid

import pytest

from src.ServiceDefinitions.BaseService import ServiceExceptionWithCode
from src.ServiceDefinitions.Publications import AuthorshipService
from src.ServiceDefinitions.main import resolve_service
from tests.services.publication_service_support import publication_service_ctx


@pytest.mark.asyncio
async def test_authorship_service_crud_and_relationship_filters(publication_service_ctx):
    ctx = publication_service_ctx
    service = ctx.Services.AuthorshipService
    assert service is AuthorshipService
    assert resolve_service("Authorship") is AuthorshipService

    publication = await ctx.Services.PublicationService.Create(
        ctx,
        await ctx.Services.PublicationService.Model(ctx, title="Research"),
    )
    author = await ctx.Services.AuthorService.Create(
        ctx,
        await ctx.Services.AuthorService.Model(
            ctx, first_name="Grace", last_name="Hopper"
        ),
    )
    authorship = await service.CreateAuthorship(
        ctx,
        await service.Model(
            ctx,
            publication_id=publication.id,
            author_id=author.id,
            position=1,
            corresponding_author=True,
        ),
    )

    loaded = await service.ViewAuthorship(ctx, authorship.id)
    assert loaded.publication_id == publication.id
    assert loaded.author_id == author.id
    assert loaded.corresponding_author is True
    assert [
        row.id
        for row in await service.ReadPage(
            ctx, where={"publication_id": {"_eq": publication.id}}
        )
    ] == [authorship.id]
    assert [
        row.id
        for row in await service.ReadPage(
            ctx, where={"author_id": {"_eq": author.id}}
        )
    ] == [authorship.id]

    loaded.position = 2
    updated = await service.UpdateAuthorship(ctx, loaded)
    assert updated.position == 2

    await service.DeleteAuthorship(ctx, updated)
    assert await service.ReadById(ctx, authorship.id) is None


@pytest.mark.asyncio
async def test_view_authorship_raises_for_missing_id(publication_service_ctx):
    with pytest.raises(ServiceExceptionWithCode) as exc_info:
        await AuthorshipService.ViewAuthorship(publication_service_ctx, uuid.uuid4())

    assert exc_info.value.code == "authorship_not_found"
