# PyInspector – statický analyzátor Python projektů

PyInspector prochází Python projekt **bez jeho spuštění**, měří jeho strukturu a hledá potenciální problémy. Je to zjednodušená obdoba nástrojů `pylint` nebo `ruff`. Analýza je postavená na standardním modulu `ast`, který převede Python kód do stromové reprezentace.

Semestrální projekt do předmětu **Úvod do Pythonu (UAI/324)**, Přírodovědecká fakulta JU.

---

## Požadavky

- Python **3.10+**
- **Žádné externí závislosti**: analyzátor používá jen standardní knihovnu (`ast`, `pathlib`, `dataclasses`, `abc`, `argparse`, `sys`, `collections`, `html`).
- Pro spuštění testů: `pytest`.

## Spuštění

Z kořenové složky repozitáře:

```bash
python -m pyinspector <složka_projektu>
```

Příklad:

```bash
python -m pyinspector ./eshop
```

Volitelně lze balíček nainstalovat a používat příkaz `pyinspector`:

```bash
pip install -e .
pyinspector ./eshop
```

Nápověda: `python -m pyinspector --help`. Pokud složka neexistuje nebo nejde o složku, program vypíše chybu na standardní chybový výstup (stderr) a skončí s návratovým kódem `1`.

## Ukázka výstupu

```
main.py:1: UNUSED_IMPORT - Import 'database' is not used.
users.py:10: TOO_MANY_ARGUMENTS - Function create_user has 6 parameters.
database.py:20: COMPLEX_FUNCTION - Function load_orders has complexity 12, exceeding limit of 10.

Total files analyzed: 4
Total functions: 32
Total classes: 6
Total imports: 18
Total syntax errors: 0
Total issues found: 3

Import graph:
main
  +-- database
  +-- users
  |     +-- database
  +-- utils

No circular imports.
```

Každý nález obsahuje **soubor, řádek, kód pravidla a vysvětlení**. Nálezy jsou seřazené podle souboru a řádku, takže výstup je **deterministický** a vhodný pro testování.

V terminálu je výstup **barevný**: závažné nálezy (`SYNTAX_ERROR`, `COMPLEX_FUNCTION`) červeně, ostatní žlutě, umístění šedě. Když se výstup přesměruje do souboru nebo jiného programu (např. v testech), barvy se automaticky vypnou.

---

## Pravidla a jak se počítají metriky

Pravidla `TOO_MANY_ARGUMENTS`, `COMPLEX_FUNCTION` a `LONG_FUNCTION` kontrolují běžné funkce (`def`) i asynchronní funkce (`async def`). `DEEP_NESTING` a `UNUSED_IMPORT` kontrolují i kód na úrovni modulu (mimo funkce).

| Kód | Co hlídá | Výchozí limit |
|---|---|---|
| `TOO_MANY_ARGUMENTS` | příliš mnoho parametrů funkce | 5 |
| `DEEP_NESTING` | příliš hluboké vnoření bloků | 3 |
| `UNUSED_IMPORT` | importované jméno se v modulu nepoužívá | – |
| `COMPLEX_FUNCTION` | vysoká cyklomatická složitost | 10 |
| `LONG_FUNCTION` | příliš dlouhá funkce | 50 řádků |
| `SYNTAX_ERROR` | soubor nejde naparsovat | – |
| `CIRCULAR_IMPORT` | kruhová závislost mezi lokálními moduly | – |

Nález vzniká, když hodnota limit **překročí** (hodnota rovná limitu je v pořádku).

### TOO_MANY_ARGUMENTS

Počet parametrů funkce je součet:

- poziční parametry (včetně parametrů před `/`),
- keyword-only parametry (za `*`),
- `+1` za `*args`,
- `+1` za `**kwargs`.

Pokud se první parametr jmenuje `self` nebo `cls`, **nepočítá se**: u metod nejde o skutečný argument volajícího.

Příklad: `def flex(a, *args, b, c, d, e, **kwargs)` má 7 parametrů.

### DEEP_NESTING

Hloubku vnoření zvyšují bloky `if`, `for`, `async for`, `while` a `try`. Každý další vnořený blok zvyšuje hloubku o 1. Bloky `with`, `async with`, `match` a `try/except*` se nepočítají.

`elif` se počítá jako další vnořený `if`, protože v AST leží ve větvi `orelse` předchozího `if`.

```python
if a:                # hloubka 1
    for x in y:      # hloubka 2
        if x:        # hloubka 3
            while z: # hloubka 4 → překračuje limit 3
                ...
```

Nález se hlásí pro každý blok nad limitem. Vnořená funkce začíná s hloubkou 0 a po jejím konci se obnoví předchozí hloubka.

### UNUSED_IMPORT

Pravidlo zjistí všechna jména zavedená příkazy `import` a `from ... import` a ohlásí ta, která se v modulu nikde nečtou.

- Za použití se považuje výskyt jména ve výrazu (uzel `ast.Name` v kontextu čtení). U `os.path.join(...)` stačí výskyt `os`.
- Kontroluje se jméno, pod kterým je import v modulu dostupný:
  - `import numpy as np` → `np`,
  - `import a.b` → `a`,
  - `from x import y` → `y`.
- Ve zprávě se ukazuje původní název importu.
- `from x import *` se přeskakuje.
- `from __future__ import ...` se přeskakuje (mění chování překladače, jména se v kódu nepoužívají).
- Použití se hledá v celém souboru, bez rozlišení oborů platnosti (scope).

### COMPLEX_FUNCTION

Používá se **zjednodušená cyklomatická složitost**:

- základ funkce = **1**,
- **+1** za každé `if` (včetně `elif`), `for`, `async for`, `while`, `try`,
- logické výrazy `and` / `or` přidávají **počet operandů − 1**, tj. +1 za každý další operand.

Příklad: `if a and b and c:` přidá 1 za `if` a 2 za výraz se třemi operandy. Celková složitost funkce s touto jedinou podmínkou je tedy `1 + 1 + 2 = 4`.

Nepočítají se: `except`, `with`, ternární výraz (`x if c else y`), `if` v comprehension a `match/case`. Logické výrazy `and` / `or` se ale přičítají všude v těle funkce, tedy i uvnitř podmínky v comprehension, ternárního výrazu nebo `lambda` (např. `[x for x in xs if a and b]` přidá +1).

Vnořené funkce se do složitosti vnější funkce nepočítají, hodnotí se samostatně.

### LONG_FUNCTION

Délka funkce = `end_lineno - lineno + 1`, tj. počet řádků od řádku s `def` po poslední řádek těla. Počítají se i prázdné řádky, komentáře a docstring.

### SYNTAX_ERROR

Pokud soubor nejde naparsovat, zapíše se nález `SYNTAX_ERROR` a **analýza pokračuje** dalšími soubory. Důvodem může být:

- syntaktická chyba: nález má číslo řádku chyby;
- soubor nejde dekódovat (kódování se určuje stejně jako v Pythonu: UTF-8, BOM nebo deklarace `# -*- coding: ... -*-`), soubor nejde přečíst (např. chybějící práva), obsahuje nulový bajt nebo je příliš hluboko vnořený: nález má řádek `0`, pokud chyba číslo řádku nenese.

Pokud selže samotné pravidlo, zapíše se nález `RULE_ERROR` (řádek `0`) a analýza pokračuje dalšími pravidly a soubory.

### CIRCULAR_IMPORT

Pokud se najde kruhová závislost mezi moduly, zapíše se nález `CIRCULAR_IMPORT` a **analýza pokračuje** dalšími soubory. Nález obsahuje seznam modulů zapojených do cyklu.

```
   database.py:1: CIRCULAR_IMPORT - Circular import: database -> users -> database
```

---

## Analýza celého projektu: graf importů

PyInspector nehodnotí jen izolované soubory, ale i vazby mezi nimi.

1. **Sběr importů**: z každého souboru se vezmou názvy importovaných modulů. Bere se jen první část názvu (`os.path` → `os`). Relativní importy (`from . import x`) se zatím přeskakují.
2. **Rozlišení modulů**: **projektový** modul je takový, pro který v projektu existuje soubor (`users.py` → `users`). Ostatní (standardní knihovna jako `os`, `math`, `sqlite3` i externí balíčky) se do grafu nezahrnují.
3. **Graf** je slovník `modul → množina projektových modulů, které importuje`.
4. **Kruhové závislosti** se hledají průchodem do hloubky (DFS). Program si pamatuje aktuální cestu; pokud narazí na modul, který už na cestě je, našel cyklus. Již prozkoumané moduly se znovu neprocházejí, proto se hlásí **aspoň jeden cyklus na každou zpětnou hranu**, ne nutně všechny cykly (např. u `a → b → c → a` a `a → c` se vypíše jen první cyklus). Každý nalezený cyklus se převede na běžný nález `CIRCULAR_IMPORT`, který se objeví ve warning výstupu, v celkovém počtu problémů, v textovém reportu i v HTML reportu.
   ```
   Circular imports:
     database -> users -> database
   ```
5. **Strom importů** začíná u modulů, které nikdo neimportuje (vstupní body, např. `main`). Při cyklu se strom dál nezanořuje, aby výpis nebyl nekonečný. Modul, jehož závislosti už byly jednou vypsány, se při dalším výskytu označí `(*)` a jeho podstrom se neopakuje. Moduly, na které se z vstupních bodů nedá dojít (skupina modulů, které se importují jen navzájem v cyklu), se vypíšou na konci jako samostatné stromy. Prázdný projekt vypíše `(no modules)`.

---

## Známá omezení

- **`UNUSED_IMPORT`:**
  - neřeší `__all__`: import, který se jen re-exportuje, se nahlásí jako nepoužitý;
  - nevidí jména použitá pouze v řetězcových anotacích (`"Foo"`).
- **Graf importů:**
  - název modulu se odvozuje z názvu souboru (bez složky); relativní importy se zatím přeskakují;
  - nepodporuje balíčky: `pkg/__init__.py` se v grafu objeví jako modul `__init__`, `pkg/db.py` jako `db` a `import pkg.db` se zkrátí na `pkg`, ke kterému žádný soubor neexistuje, takže hrana chybí;
  - dva soubory se stejným názvem v různých složkách (`a/utils.py`, `b/utils.py`) splynou do jednoho uzlu `utils`.
- **Symlinky:** soubory se hledají přes `Path.rglob`, takže symlinky na složky se nenásledují, symlinky na jednotlivé `.py` soubory se analyzují (i když vedou mimo projekt). Chování se může lišit podle verze Pythonu.

---

## Konfigurace limitů

Limity lze nastavit přímo z příkazové řádky:

```bash
python -m pyinspector ./eshop --max-args 7 --max-complexity 15
```

Hodnoty musí být celá čísla alespoň `1`, jinak argparse vypíše chybu a skončí s kódem `2`.

| Volba | Výchozí hodnota |
|---|---|
| `--max-args` | 5 |
| `--max-nesting` | 3 |
| `--max-complexity` | 10 |
| `--max-function-length` | 50 |

Ve výchozím stavu jsou limity v datové třídě `Config` (`pyinspector/models.py`):

```python
@dataclass
class Config:
    max_args: int = 5
    max_nesting: int = 3
    max_complexity: int = 10
    max_function_length: int = 50
```

Při použití z Pythonu lze vlastní limity předat analyzátoru:

```python
from pyinspector.analyzer import Analyzer
from pyinspector.models import Config

findings, stats = Analyzer(Config(max_args=7, max_function_length=30)).analyze("./eshop")
```

## HTML report

Kromě textového výstupu lze uložit samostatný HTML report (jeden soubor, bez externích závislostí) se statistikami, filtrovatelnou tabulkou nálezů a grafem importů, ve kterém jsou kruhové závislosti zvýrazněné červeně:

```bash
python -m pyinspector ./eshop --html report.html
```

Textový výstup do terminálu zůstává stejný; navíc se vypíše `HTML report saved to report.html`.

## Ignorované složky

Při procházení projektu se přeskakují složky `venv`, `.venv`, `.git` a `__pycache__`. Hledají se jen v cestě **uvnitř** analyzované složky, takže projekt, který sám leží např. ve složce `venv`, se analyzuje normálně.

---

## Architektura

```
pyinspector/
├── __main__.py      # CLI: python -m pyinspector <složka> [volby]
├── analyzer.py      # prochází soubory, parsuje AST, spouští pravidla, počítá statistiky
├── models.py        # datové třídy Finding, Config, Stats, Context
├── registry.py      # základní třída Rule, dekorátor @register_rule, registr RULES
├── report.py        # textový (barevný) report
├── html_report.py   # samostatný HTML report (--html)
├── imports.py       # graf importů, kruhové závislosti, strom
└── rules/           # jednotlivá pravidla
tests/               # unit a integrační testy (pytest)
```

Průběh analýzy:

1. `Analyzer` najde všechny `.py` soubory (seřazené, bez ignorovaných složek).
2. Každý soubor převede pomocí `ast.parse` na strom.
3. Pro každý strom spustí všechna zaregistrovaná pravidla `check(tree, context)`.
4. Pravidla vrací nálezy typu `Finding`; analyzátor zároveň počítá `Stats`.
5. `report.py` vytvoří textový výstup, `imports.py` přidá graf importů.

### Přidání nového pravidla

Architektura umožňuje přidat pravidlo **bez úprav analyzátoru**:

1. Vytvořit soubor v `pyinspector/rules/`:

   ```python
   import ast

   from pyinspector.models import Finding
   from pyinspector.registry import Rule, register_rule


   @register_rule
   class MyRule(Rule):
       code = "MY_RULE"

       def check(self, tree, context):
           for node in ast.walk(tree):
               ...
               yield Finding(
                   file=context.file,
                   line=node.lineno,
                   code=self.code,
                   message="...",
               )
   ```

2. Přidat import do `pyinspector/rules/__init__.py`:

   ```python
   from pyinspector.rules import my_rule
   ```

Dekorátor `@register_rule` pravidlo zapíše do registru a analyzátor ho automaticky spustí.

---

## Testy

```bash
python -m pytest
```

Testy obsahují:

- **unit testy** pro každé pravidlo (hraniční hodnoty, `async` funkce, vnořené funkce),
- **testy importního grafu**: top-level importy, ignorované složky, syntaktické chyby, krátké i dlouhé cykly, strom importů a sdílené závislosti,
- **testy `CIRCULAR_IMPORT`**: cyklus se převede na běžný nález a zahrne se do textového i HTML reportu,
- **testy HTML reportu**: statistiky, tabulka nálezů, escape HTML, filtrování pravidel a zvýraznění kruhových závislostí,
- **integrační testy**: analýza více souborů, pokračování po syntaktické chybě, deterministické pořadí, chybné cesty, textový report a spuštění CLI jako podprocesu.

---

## Tým

- Nehasil Petr
- David Vesely
- Maksym Yarmoliuk
