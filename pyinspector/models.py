from dataclasses import dataclass


@dataclass(order=True)
class Finding:
    file: str # file name
    line: int # где проблема найдена
    code: str # что это за проблема
    message: str # что она нарушила 


@dataclass
class Config:
    max_args: int = 5  # максимальная допустимая количество аргументов
    max_nesting: int = 3  # максимальная вложенность блоков (if, for, while, try)
    max_complexity: int = 10  # максимальная количество развилок в функции
    max_function_length: int = 50  # максимальная длинна функции в строках


@dataclass
class Stats:
    files: int = 0
    functions: int = 0
    classes: int = 0
    imports: int = 0
    syntax_errors: int = 0


@dataclass
class Context:
    file: str
    config: Config