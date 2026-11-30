import datetime
import uuid

import pytest

from src.ServiceDefinitions.BaseService import ServiceExceptionWithCode
from src.ServiceDefinitions.Publications import PublicationService
from src.ServiceDefinitions.main import resolve_service
from tests.services.publication_service_support import publication_service_ctx


@pytest.mark.asyncio
async def test_publication_service_crud_and_filter(publication_service_ctx):
    ctx = publication_service_ctx
    service = ctx.Services.PublicationService
    assert service is PublicationService
    assert resolve_service("Publication") is PublicationService

    journal = await ctx.Services.JournalService.Create(
        ctx, await ctx.Services.JournalService.Model(ctx, name="Test journal")
    )
    publication_type = await ctx.Services.PublicationTypeService.Create(
        ctx,
        await ctx.Services.PublicationTypeService.Model(
            ctx, name="test-article", label="Test article"
        ),
    )
    publication = await service.CreatePublication(
        ctx,
        await service.Model(
            ctx,
            title="Original title",
            year=datetime.datetime(2025, 1, 1),
            journal_id=journal.id,
            publication_type_id=publication_type.id,
        ),
    )

    loaded = await service.ViewPublication(ctx, publication.id)
    assert loaded.title == "Original title"
    assert loaded.journal_id == journal.id
    assert loaded.publication_type_id == publication_type.id
    assert await service.ReadPage(
        ctx, where={"journal_id": {"_eq": journal.id}}
    ) == [loaded]

    loaded.title = "Updated title"
    updated = await service.UpdatePublication(ctx, loaded)
    assert updated.title == "Updated title"

    await service.DeletePublication(ctx, updated)
    assert await service.ReadById(ctx, publication.id) is None


@pytest.mark.asyncio
async def test_view_publication_raises_for_missing_id(publication_service_ctx):
    with pytest.raises(ServiceExceptionWithCode) as exc_info:
        await PublicationService.ViewPublication(publication_service_ctx, uuid.uuid4())

    assert exc_info.value.code == "publication_not_found"
