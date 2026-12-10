import strawberry

from .PublicationGQLModel import PublicationGQLModel, PublicationInputFilter, PublicationMutation, PublicationQueries


@strawberry.interface(description='Publication domain queries')
class Query_Publication(PublicationQueries):
    pass

@strawberry.interface(description='Publication domain mutations')
class Mutation_Publication(PublicationMutation):
    pass

__all__ = [
    'PublicationGQLModel', 'PublicationInputFilter', 'Query_Publication',
    'Mutation_Publication'
]   
