import strawberry
from src.GraphTypeDefinitions.Domain_Events import Query_Domain_Events
from src.GraphTypeDefinitions.Publication.PublicationGQLModel import PublicationQueries


@strawberry.type(description='Root query')
class Query(Query_Domain_Events, PublicationQueries):
    pass
