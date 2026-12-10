import datetime
import typing

import strawberry
from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.gqlpermissions.LoadDataExtension import LoadDataExtension
from uoishelpers.gqlpermissions.RbacProviderExtension import RbacProviderExtension
from uoishelpers.gqlpermissions.UserAccessControlExtension import UserAccessControlExtension
from uoishelpers.gqlpermissions.UserRoleProviderExtension import UserRoleProviderExtension
from uoishelpers.resolvers import (
    DeleteError,
    InsertError,
    InputModelMixin,
    PageResolver,
    UpdateError,
    ScalarResolver,
    VectorResolver,
    createInputs2,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType


PublicationGQLModel = typing.Annotated['PublicationGQLModel', strawberry.lazy('.PublicationGQLModel')]
publicationInputFilter = typing.Annotated['PublicationInputFilter', strawberry.lazy('.PublicationGQLModel')]


@createInputs2
class PublicationInputFilter:
    title: str
    id: IDType

@strawberry.federation.type(description='Entity representing a Publication', keys=['id'])
class PublicationGQLModel(BaseGQLModel):
    LoaderName = 'PublicationModel'

    id: IDType = strawberry.federation.field(description='Unique identifier of the publication')
    title: typing.Optional[str] = strawberry.federation.field(default=None, description='Title of the publication')
    publication_type_id: typing.Optional[IDType] = strawberry.federation.field(default=None, description='Identifier of the publication type')
    year: typing.Optional[datetime.datetime] = strawberry.federation.field(default=None, description='Year of) the publication')
    language: typing.Optional[str] = strawberry.federation.field(default=None, description='Language of the publication')
    abstract: typing.Optional[str] = strawberry.federation.field(default=None, description='Abstract or brief descriptionof the publication')
    doi: typing.Optional[str] = strawberry.federation.field(default=None, description='DOI of the publication, if available')
    journal_id: typing.Optional[IDType] = strawberry.federation.field(default=None, description='Identifier of the journal in which the publication was published')
    volume: typing.Optional[str] = strawberry.federation.field(default=None, description='Volume of the journal')
    issue: typing.Optional[str] = strawberry.federation.field(default=None, description='Issue of the journal')
    pages: typing.Optional[str] = strawberry.federation.field(default=None, description='Page range of the publication')
                                                                           




@strawberry.interface(description='Publication queries')
class PublicationQueries:
    publication_by_id: typing.Optional[PublicationGQLModel] = strawberry.field(description='get a publication by id', permission_classes=[OnlyForAuthentized], resolver=PublicationGQLModel.load_with_loader)
    publication_page: typing.List[PublicationGQLModel] = strawberry.field(description='get a page of publications', permission_classes=[OnlyForAuthentized], resolver=PageResolver[PublicationGQLModel](whereType=PublicationInputFilter))

@strawberry.input(description='Input type for updating a Publication')
class PublicationUpdateGQLModel:
    id: IDType = strawberry.field(description='Publication ID')
    lastchange: datetime.datetime = strawberry.field(description='timestamp')
    title: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Title of the publication')
    publication_type_id: typing.Optional[IDType] = strawberry.field(default=strawberry.UNSET, description='Identifier of the publication type')
    year: typing.Optional[datetime.datetime] = strawberry.field(default=strawberry.UNSET, description='Year of the publication')
    language: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Language of the publication')
    abstract: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Abstract or brief description of the publication')
    doi: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='DOI of the publication, if available')
    journal_id: typing.Optional[IDType] = strawberry.field(default=strawberry.UNSET, description='Identifier of the journal in which the publication was published')
    volume: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Volume of the journal')
    issue: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Issue of the journal')
    pages: typing.Optional[str] = strawberry.field(default=strawberry.UNSET, description='Page range of the publication')
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for creating a Publication')
class PublicationInsertGQLModel(InputModelMixin):
    getLoader = PublicationGQLModel.getLoader

    id: typing.Optional[IDType] = strawberry.field(default=None, description='Client generated publication id')
    title: str = strawberry.field(description='Title of the publication')
    publication_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Identifier of the publication type')
    year: typing.Optional[datetime.datetime] = strawberry.field(default=None, description='Year of the publication')
    language: typing.Optional[str] = strawberry.field(default=None, description='Language of the publication')
    abstract: typing.Optional[str] = strawberry.field(default=None, description='Abstract or brief description of the publication')
    doi: typing.Optional[str] = strawberry.field(default=None, description='DOI of the publication, if available')
    journal_id: typing.Optional[IDType] = strawberry.field(default=None, description='Identifier of the journal in which the publication was published')
    volume: typing.Optional[str] = strawberry.field(default=None, description='Volume of the journal')
    issue: typing.Optional[str] = strawberry.field(default=None, description='Issue of the journal')
    pages: typing.Optional[str] = strawberry.field(default=None, description='Page range of the publication')
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for deleting a Publication')
class PublicationDeleteGQLModel:
    id: IDType = strawberry.field(description='Publication ID')
    lastchange: datetime.datetime = strawberry.field(description='timestamp')




@strawberry.interface(description='Publication mutations')
class PublicationMutation:
    @strawberry.mutation(
        description='Insert a Publication',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, PublicationGQLModel](roles=['administrátor']),
            UserRoleProviderExtension[InsertError, PublicationGQLModel](),
            RbacProviderExtension[InsertError, PublicationGQLModel](),
        ],
    )
    async def publication_insert(self, info: ApplicationInfo, publication: PublicationInsertGQLModel, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[PublicationGQLModel, InsertError[PublicationGQLModel]]:
        publication.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.PublicationService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=publication),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[PublicationGQLModel], code='c2980f1a-eb73-4cd7-960b-94bf16dfa993', location='publication_insert', _input=publication),
            OK=PublicationGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update a Publication',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, PublicationGQLModel](roles=['administrátor']),
            UserRoleProviderExtension[UpdateError, PublicationGQLModel](),
            RbacProviderExtension[UpdateError, PublicationGQLModel](),
            LoadDataExtension[UpdateError, PublicationGQLModel](),
        ],
    )
    async def publication_update(self, info: ApplicationInfo, publication: PublicationUpdateGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[PublicationGQLModel, UpdateError[PublicationGQLModel]]:
        service = info.ServiceCtx.Services.PublicationService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=publication),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[PublicationGQLModel], code='665aecd2-16a4-4560-a828-e043ee61e6d0', location='publication_update', _input=publication, _entity=PublicationGQLModel.from_dataclass(db_row)),
            OK=PublicationGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete an Publication',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, PublicationGQLModel](roles=['administrátor']),
            UserRoleProviderExtension[DeleteError, PublicationGQLModel](),
            RbacProviderExtension[DeleteError, PublicationGQLModel](),
            LoadDataExtension[DeleteError, PublicationGQLModel](),
        ],
    )
    async def publication_delete(self, info: ApplicationInfo, publication: PublicationDeleteGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Optional[DeleteError[PublicationGQLModel]]:
        service = info.ServiceCtx.Services.PublicationService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=publication),
            Error=service.CreateErrorCallback(ErrorClass=DeleteError[PublicationGQLModel], code='4e9caf74-4dce-4c11-bfe3-278f822c217c', location='publication_delete', _input=publication, _entity=PublicationGQLModel.from_dataclass(db_row)),
            OK=lambda result: None,
        )
