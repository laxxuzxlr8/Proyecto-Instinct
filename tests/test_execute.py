from language.errors import Location
from language.context import ExecContext
from language.control import Jump, CONTINUE, END_TURN
from language.ast import Label, Assignment, Goto, ConditionalGoto, ActionCall, Literal

L = Location(1, 1)


class FakeExecContext(ExecContext):
    def __init__(self, variables=None):
        self.variables = variables or {}
        self.actions = []

    def get_variable(self, name, location):
        return self.variables[name]

    def set_variable(self, name, value, location):
        self.variables[name] = value

    def call_function(self, name, args, location):
        return 0

    def perform_action(self, name, args, location):
        self.actions.append((name, args))
        return name != "say"


def test_label_continua():
    assert Label("x", L).execute(FakeExecContext()) is CONTINUE


def test_goto_devuelve_jump():
    r = Goto("flee", L).execute(FakeExecContext())
    assert isinstance(r, Jump) and r.label == "flee"


def test_assignment_fija_variable():
    ctx = FakeExecContext()
    assert Assignment("x", Literal(5, L), L).execute(ctx) is CONTINUE
    assert ctx.variables["x"] == 5


def test_conditional_goto_verdadero_salta():
    r = ConditionalGoto(Literal(1, L), "a", L).execute(FakeExecContext())
    assert isinstance(r, Jump) and r.label == "a"


def test_conditional_goto_falso_continua():
    assert ConditionalGoto(Literal(0, L), "a", L).execute(FakeExecContext()) is CONTINUE


def test_action_normal_termina_turno():
    ctx = FakeExecContext()
    r = ActionCall("move", [Literal(1, L)], L).execute(ctx)
    assert r is END_TURN
    assert ctx.actions == [("move", [1])]


def test_say_no_termina_turno():
    ctx = FakeExecContext()
    r = ActionCall("say", [Literal("hola", L)], L).execute(ctx)
    assert r is CONTINUE
