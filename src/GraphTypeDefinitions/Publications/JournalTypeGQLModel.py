import datetime
import typing

import strawberry
from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.gqlpermissions.LoadDataExtension import LoadDataExtension
from uoishelpers.gqlpermissions.UserAbsoluteAccessControlExtension import UserAbsoluteAccessControlExtension
from uoishelpers.resolvers import (
    PageResolver,
    UpdateError,
    VectorResolver,
    createInputs2,
    getUserFromInfo,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType, Relation

JournalGQLModel = typing.Annotated['JournalGQLModel', strawberry.lazy('.JournalGQLModel')]
JournalInputFilter = typing.Annotated['JournalInputFilter', strawberry.lazy('.JournalGQLModel')]


@createInputs2
class JournalTypeInputFilter:
    id: IDType
    name: str
    label: str
    description: str
    parent_id: IDType


@strawberry.federation.type(description='Category of scientific journals (e.g. scientific, professional, reviewed). Types form a tree: a type can have a parent type and subtypes.', keys=['id'])
class JournalTypeGQLModel(BaseGQLModel):
    LoaderName = 'JournalTypeModel'

    name: typing.Optional[str] = strawberry.field(default=None, description='Internal name of the journal type, e.g. scientific', permission_classes=[OnlyForAuthentized])
    label: typing.Optional[str] = strawberry.field(default=None, description='Journal type name displayed to users', permission_classes=[OnlyForAuthentized])
    description: typing.Optional[str] = strawberry.field(default=None, description='Explanation of what the journal type means', permission_classes=[OnlyForAuthentized])
    parent_id: typing.Optional[IDType] = strawberry.field(default=None, description='Parent journal type id, null for a root type', permission_classes=[OnlyForAuthentized], directives=[Relation(to='JournalTypeGQLModel')])

    children: typing.List['JournalTypeGQLModel'] = strawberry.field(description='Direct subtypes of this journal type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver['JournalTypeGQLModel'](fkey_field_name='parent_id', whereType=JournalTypeInputFilter))
    journals: typing.List[JournalGQLModel] = strawberry.field(description='Journals of this type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver[JournalGQLModel](fkey_field_name='journal_type_id', whereType=JournalInputFilter))

    # ScalarResolver nevidí cizí klíč uložený v _dbdata, proto ho čteme přes get_db_value.
    @strawberry.field(description='Parent journal type', permission_classes=[OnlyForAuthentized])
    async def parent(self, info: ApplicationInfo) -> typing.Optional['JournalTypeGQLModel']:
        return await JournalTypeGQLModel.load_with_loader(info, self.get_db_value('parent_id'))


@strawberry.interface(description='Journal type queries')
class JournalTypeQuery:
    journal_type_by_id: typing.Optional[JournalTypeGQLModel] = strawberry.field(description='Get a journal type by id', permission_classes=[OnlyForAuthentized], resolver=JournalTypeGQLModel.load_with_loader)
    journal_type_page: typing.List[JournalTypeGQLModel] = strawberry.field(description='Get a filtered page of journal types', permission_classes=[OnlyForAuthentized], resolver=PageResolver[JournalTypeGQLModel](whereType=JournalTypeInputFilter))


@strawberry.input(description='Input type for updating a journal type, omitted fields stay unchanged')
class JournalTypeUpdateGQLModel:
    id: IDType = strawberry.field(description='Journal type id')
    lastchange: datetime.datetime = strawberry.field(description='Last known timestamp, the update fails if it is outdated')
    name: typing.Optional[str] = strawberry.field(description='Internal name of the journal type', default=strawberry.UNSET)
    label: typing.Optional[str] = strawberry.field(description='Journal type name displayed to users', default=strawberry.UNSET)
    description: typing.Optional[str] = strawberry.field(description='Explanation of what the journal type means', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.interface(description='Journal type mutations')
class JournalTypeMutation:
    # Typy časopisů nemají vlastní RBAC objekt, proto rozhoduje globální role uživatele.
    @strawberry.mutation(
        description='Update a journal type',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAbsoluteAccessControlExtension[UpdateError, JournalTypeGQLModel](roles=['administrátor']),
            LoadDataExtension[UpdateError, JournalTypeGQLModel](),
        ],
    )
    async def journal_type_update(self, info: ApplicationInfo, journal_type: JournalTypeUpdateGQLModel, db_row: typing.Any, user_roles: typing.List[dict]) -> typing.Union[JournalTypeGQLModel, UpdateError[JournalTypeGQLModel]]:
        journal_type.changedby_id = IDType(getUserFromInfo(info)['id'])
        service = info.ServiceCtx.Services.JournalTypeService
        return await service.ExecuteServiceMethod(
            service.UpdateOrFail(ctx=info.ServiceCtx, entity=journal_type),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[JournalTypeGQLModel], code='12e9c888-dc1c-440d-abce-a180d3de9fda', location='journal_type_update', _input=journal_type, _entity=JournalTypeGQLModel.from_dataclass(db_row)),
            OK=JournalTypeGQLModel.from_dataclass,
        )
