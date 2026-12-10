import strawberry

from .JournalGQLModel import JournalGQLModel, JournalInputFilter, JournalMutation, JournalQuery
from .JournalTypeGQLModel import JournalTypeGQLModel, JournalTypeInputFilter, JournalTypeMutation, JournalTypeQuery


@strawberry.interface(description='Publication domain queries')
class Query_Domain_Publications(JournalQuery, JournalTypeQuery):
    pass


@strawberry.interface(description='Publication domain mutations')
class Mutation_Domain_Publications(JournalMutation, JournalTypeMutation):
    pass


__all__ = [
    'JournalGQLModel', 'JournalInputFilter', 'JournalTypeGQLModel', 'JournalTypeInputFilter',
    'Query_Domain_Publications', 'Mutation_Domain_Publications',
]
