"""Společné rozhraní pravidel a registr, do kterého se pravidla přidávají dekorátorem."""

import ast
from abc import ABC, abstractmethod
from collections.abc import Iterable

from pyinspector.models import Context, Finding


class Rule(ABC):
    """
    Abstraktní předek všech pravidel.

    Attributes:
        code: Kód pravidla, který se objeví v nálezech.
    """

    code: str = ""

    @abstractmethod
    def check(self, tree: ast.AST, context: Context) -> Iterable[Finding]:
        """
        Zkontroluje AST strom souboru a vrátí nalezené problémy.

        Args:
            tree: AST strom analyzovaného souboru.
            context: Kontext analýzy obsahující konfiguraci a cestu k souboru.

        Returns:
            Nálezy jako seznam nebo generátor.
        """
        ...


# Seznam všech registrovaných pravidel; plní ho dekorátor register_rule.
RULES: list[type[Rule]] = []


def register_rule(cls: type[Rule]) -> type[Rule]:
    """
    Dekorátor, který přidá třídu pravidla do RULES.

    Args:
        cls: Třída pravidla.

    Returns:
        Tutéž třídu beze změny, aby šla dál používat pod svým jménem.
    """
    RULES.append(cls)
    return cls
