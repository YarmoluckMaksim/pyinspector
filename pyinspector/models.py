"""Datové třídy sdílené analyzátorem, pravidly a reportem."""

from dataclasses import dataclass


@dataclass(order=True)
class Finding:
    """
    Jeden nalezený problém v kódu.

    Pořadí polí určuje řazení nálezů (order=True): podle souboru,
    potom podle řádku.

    Attributes:
        file: Cesta k souboru relativně ke kořeni projektu.
        line: Číslo řádku, na kterém problém začíná.
        code: Kód pravidla, např. TOO_MANY_ARGUMENTS.
        message: Popis problému.
    """

    file: str
    line: int
    code: str
    message: str


@dataclass
class Config:
    """
    Limity, podle kterých pravidla rozhodují o nálezu.

    Attributes:
        max_args: Maximální počet parametrů funkce.
        max_nesting: Maximální hloubka vnoření bloků (if, for, while, try).
        max_complexity: Maximální cyklomatická složitost funkce.
        max_function_length: Maximální počet řádků funkce.
    """

    max_args: int = 5
    max_nesting: int = 3
    max_complexity: int = 10
    max_function_length: int = 50


@dataclass
class Stats:
    """
    Souhrnné statistiky analyzovaného projektu.

    Attributes:
        files: Počet analyzovaných souborů.
        functions: Počet funkcí a metod (včetně asynchronních).
        classes: Počet tříd.
        imports: Počet příkazů import a from ... import.
        syntax_errors: Počet souborů, které nešlo načíst nebo naparsovat.
    """

    files: int = 0
    functions: int = 0
    classes: int = 0
    imports: int = 0
    syntax_errors: int = 0


@dataclass
class Context:
    """
    Informace, které pravidlo dostane spolu s AST stromem souboru.

    Attributes:
        file: Cesta k analyzovanému souboru relativně ke kořeni projektu.
        config: Konfigurace limitů.
    """

    file: str
    config: Config
