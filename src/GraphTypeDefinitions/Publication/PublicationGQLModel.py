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
