from abc import ABC, abstractmethod


class Rule(ABC): # abstraktni class pro vsechny kontrolory
    code: str = ""

    @abstractmethod
    def check(self, tree, context):
        ...


RULES: list[type[Rule]] = [] # list do kteryho dekorator pridava vsechny kontrolory


def register_rule(cls): # metoda prida kontrolora do listu RULES
    RULES.append(cls)
    return cls