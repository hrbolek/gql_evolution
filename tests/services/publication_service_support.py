import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.DBDefinitions import BaseDBModel
from src.Dataloaders import LoaderMap
from src.ServiceDefinitions.ServiceContext import ServiceContext


@pytest_asyncio.fixture
async def publication_service_ctx():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(BaseDBModel.metadata.create_all)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions() as session:
            yield ServiceContext(loaders=LoaderMap(session), session=session)
    finally:
        await engine.dispose()
