from uoishelpers.dataloaders.IDLoader import IDLoader

from src.DBDefinitions import AuthorModel
from src.ServiceDefinitions.BaseService import BaseService, ServiceExceptionWithCode
from src.ServiceDefinitions.ServiceContext import ServiceContext

class AuthorService(BaseService[IDLoader[AuthorModel]]):
    @classmethod
    async def getLoader(cls, ctx: ServiceContext) -> IDLoader[AuthorModel]:
        return ctx.loaders.AuthorModel

    @classmethod
    async def CreateAuthor(cls, ctx: ServiceContext, entity):
        return await cls.Create(ctx, entity)

    @classmethod
    async def UpdateAuthor(cls, ctx: ServiceContext, entity):
        return await cls.Update(ctx, entity)
    
    @classmethod
    async def DeleteAuthor(cls, ctx: ServiceContext, entity):
        return await cls.Delete(ctx, entity)

    @classmethod
    async def ViewAuthor(cls, ctx: ServiceContext, author_id):
        loader = await cls.getLoader(ctx)
        author = await loader.load(author_id)
        if author is None:
            raise ServiceExceptionWithCode('Author not found', code='author_not_found')
        return author