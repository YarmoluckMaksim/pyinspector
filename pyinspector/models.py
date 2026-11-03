from dataclasses import dataclass


@dataclass(order=True)
class Finding:
    file: str 
    line: int 
    code: str # kod pravidla napr TOO_MANY_ARGUMENTS
    message: str # popis problemu 


@dataclass
class Config:
    max_args: int = 5
    max_nesting: int = 3  # max hloubka vnoreni bloku (if, for, while, try)
    max_complexity: int = 10  # max cyklomaticka slozitost funkce
    max_function_length: int = 50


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