import datetime
import typing

import strawberry
from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.gqlpermissions.LoadDataExtension import LoadDataExtension
from uoishelpers.gqlpermissions.UserAbsoluteAccessControlExtension import UserAbsoluteAccessControlExtension
from uoishelpers.resolvers import (
    PageResolver,
    UpdateError,
    createInputs2,
    getUserFromInfo,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType, Relation

from .JournalTypeGQLModel import JournalTypeGQLModel


@createInputs2
class JournalInputFilter:
    id: IDType
    name: str
    short_name: str
    journal_type_id: IDType
    issn: str
    eissn: str
    publisher: str
    website: str


@strawberry.federation.type(description='Scientific or professional journal in which publications are issued, e.g. Nature or IEEE Access', keys=['id'])
class JournalGQLModel(BaseGQLModel):
    LoaderName = 'JournalModel'

    name: typing.Optional[str] = strawberry.field(default=None, description='Full journal name', permission_classes=[OnlyForAuthentized])
    short_name: typing.Optional[str] = strawberry.field(default=None, description='Abbreviated journal name', permission_classes=[OnlyForAuthentized])
    journal_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Journal type id', permission_classes=[OnlyForAuthentized], directives=[Relation(to='JournalTypeGQLModel')])
    issn: typing.Optional[str] = strawberry.field(default=None, description='ISSN of the printed journal', permission_classes=[OnlyForAuthentized])
    eissn: typing.Optional[str] = strawberry.field(default=None, description='ISSN of the electronic journal', permission_classes=[OnlyForAuthentized])
    publisher: typing.Optional[str] = strawberry.field(default=None, description='Journal publisher', permission_classes=[OnlyForAuthentized])
    website: typing.Optional[str] = strawberry.field(default=None, description='Journal website', permission_classes=[OnlyForAuthentized])

    # ScalarResolver nevidí cizí klíč uložený v _dbdata, proto ho čteme přes get_db_value.
    @strawberry.field(description='Type (category) of the journal', permission_classes=[OnlyForAuthentized])
    async def journal_type(self, info: ApplicationInfo) -> typing.Optional[JournalTypeGQLModel]:
        return await JournalTypeGQLModel.load_with_loader(info, self.get_db_value('journal_type_id'))


@strawberry.interface(description='Journal queries')
class JournalQuery:
    journal_by_id: typing.Optional[JournalGQLModel] = strawberry.field(description='Get a journal by id', permission_classes=[OnlyForAuthentized], resolver=JournalGQLModel.load_with_loader)
    journal_page: typing.List[JournalGQLModel] = strawberry.field(description='Get a filtered page of journals', permission_classes=[OnlyForAuthentized], resolver=PageResolver[JournalGQLModel](whereType=JournalInputFilter))


@strawberry.input(description='Input type for updating a journal, omitted fields stay unchanged')
class JournalUpdateGQLModel:
    id: IDType = strawberry.field(description='Journal id')
    lastchange: datetime.datetime = strawberry.field(description='Last known timestamp, the update fails if it is outdated')
    name: typing.Optional[str] = strawberry.field(description='Full journal name', default=strawberry.UNSET)
    short_name: typing.Optional[str] = strawberry.field(description='Abbreviated journal name', default=strawberry.UNSET)
    journal_type_id: typing.Optional[IDType] = strawberry.field(description='Journal type id', default=strawberry.UNSET)
    issn: typing.Optional[str] = strawberry.field(description='ISSN of the printed journal', default=strawberry.UNSET)
    eissn: typing.Optional[str] = strawberry.field(description='ISSN of the electronic journal', default=strawberry.UNSET)
    publisher: typing.Optional[str] = strawberry.field(description='Journal publisher', default=strawberry.UNSET)
    website: typing.Optional[str] = strawberry.field(description='Journal website', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.interface(description='Journal mutations')
class JournalMutation:
    # Časopisy nemají vlastní RBAC objekt, proto rozhoduje globální role uživatele.
    @strawberry.mutation(
        description='Update a journal',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAbsoluteAccessControlExtension[UpdateError, JournalGQLModel](roles=['administrátor']),
            LoadDataExtension[UpdateError, JournalGQLModel](),
        ],
    )
    async def journal_update(self, info: ApplicationInfo, journal: JournalUpdateGQLModel, db_row: typing.Any, user_roles: typing.List[dict]) -> typing.Union[JournalGQLModel, UpdateError[JournalGQLModel]]:
        journal.changedby_id = IDType(getUserFromInfo(info)['id'])
        service = info.ServiceCtx.Services.JournalService
        return await service.ExecuteServiceMethod(
            service.UpdateOrFail(ctx=info.ServiceCtx, entity=journal),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[JournalGQLModel], code='5bbbf168-0d1b-48ee-af56-04655bc73a4f', location='journal_update', _input=journal, _entity=JournalGQLModel.from_dataclass(db_row)),
            OK=JournalGQLModel.from_dataclass,
        )
