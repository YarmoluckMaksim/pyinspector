# This fixture is valid Python used to verify normal AST analysis.
import math


class Example:
    def method(self, first, second):
        return math.sqrt(first + second)


# This function intentionally exceeds the default parameter limit.
def create_user(name, email, role, active, team, extra):
    if active:
        return f"{name} {email}"
    return None


def simple():
    return "ok"
