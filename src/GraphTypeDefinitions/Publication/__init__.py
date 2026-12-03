import strawberry

from .PublicationGQLModel import PublicationGQLModel, PublicationInputFilter, PublicationQueries


@strawberry.interface(description='Publication domain queries')
class Query_Publication(PublicationQueries):
    pass



__all__ = [
    'PublicationGQLModel', 'PublicationInputFilter', 'Query_Publication',
]   
