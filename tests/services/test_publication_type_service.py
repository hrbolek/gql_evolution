import uuid

import pytest

from src.ServiceDefinitions.BaseService import ServiceExceptionWithCode
from src.ServiceDefinitions.Publications import PublicationTypeService
from src.ServiceDefinitions.main import resolve_service
from tests.services.publication_service_support import publication_service_ctx


@pytest.mark.asyncio
async def test_publication_type_service_crud_and_parent_filter(publication_service_ctx):
    ctx = publication_service_ctx
    service = ctx.Services.PublicationTypeService
    assert service is PublicationTypeService
    assert resolve_service("PublicationType") is PublicationTypeService

    parent = await service.CreatePublicationType(
        ctx, await service.Model(ctx, name="article", label="Article")
    )
    child = await service.CreatePublicationType(
        ctx,
        await service.Model(
            ctx,
            name="journal-article",
            label="Journal article",
            parent_id=parent.id,
        ),
    )

    loaded = await service.ViewPublicationType(ctx, child.id)
    assert loaded.parent_id == parent.id
    assert [
        row.id
        for row in await service.ReadPage(
            ctx, where={"parent_id": {"_eq": parent.id}}
        )
    ] == [child.id]

    loaded.label = "Research article"
    updated = await service.UpdatePublicationType(ctx, loaded)
    assert updated.label == "Research article"

    await service.DeletePublicationType(ctx, updated)
    assert await service.ReadById(ctx, child.id) is None


@pytest.mark.asyncio
async def test_view_publication_type_raises_for_missing_id(publication_service_ctx):
    with pytest.raises(ServiceExceptionWithCode) as exc_info:
        await PublicationTypeService.ViewPublicationType(
            publication_service_ctx, uuid.uuid4()
        )

    assert exc_info.value.code == "publication_type_not_found"
