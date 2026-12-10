import strawberry
from src.GraphTypeDefinitions.Domain_Events import Mutation_Domain_Events
from src.GraphTypeDefinitions.Publication import Mutation_Publication
from src.GraphTypeDefinitions.Publications import Mutation_Domain_Publications


@strawberry.type(description='Root mutation')
class Mutation(Mutation_Domain_Events, Mutation_Publication, Mutation_Domain_Publications):
    pass
