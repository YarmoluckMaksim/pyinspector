"""Importuje všechna analytická pravidla, aby se při spuštění automaticky zaregistrovala."""
from pyinspector.rules import too_many_arguments
from pyinspector.rules import deep_nesting
from pyinspector.rules import unused_import
from pyinspector.rules import complex_function
from pyinspector.rules import long_function