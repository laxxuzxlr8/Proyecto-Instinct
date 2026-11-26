from language.compiler import compile_creature
from language.context import ExecContext
from runtime.interpreter import run_turn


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


class State:
    def __init__(self):
        self.pc = 0


HEAD = "creature X\nfaction f\nhealth 80\nvision 6\nlifespan 400\nstart:\n"


def prog(body):
    return compile_creature(HEAD + body).program


def test_asignacion_luego_accion():
    p = prog("n = 5\nwait(1)\ngoto start\n")
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)
    assert ctx.variables["n"] == 5
    assert ctx.actions == [("wait", [1])]


def test_if_goto_salta_a_la_accion():
    p = prog("if 1 goto fight\nwait(1)\ngoto start\nfight:\nattack(1, 0, 5)\ngoto start\n")
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)
    assert ctx.actions == [("attack", [1, 0, 5])]


def test_say_no_consume_turno():
    p = prog('say("hola")\nwait(1)\ngoto start\n')
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)
    assert ctx.actions == [("say", ["hola"]), ("wait", [1])]


def test_limite_de_100_lineas_no_se_cuelga():
    p = prog("loop:\ngoto loop\n")
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)   # no debe colgarse
    assert ctx.actions == []


def test_pc_se_recuerda_entre_turnos():
    p = prog("wait(1)\nwait(2)\ngoto start\n")
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)
    run_turn(p, st, ctx)
    assert ctx.actions == [("wait", [1]), ("wait", [2])]


def test_variables_persisten_entre_turnos():
    p = prog("n = n + 1\nwait(1)\ngoto start\n")
    ctx, st = FakeExecContext(variables={"n": 0}), State()
    run_turn(p, st, ctx)
    run_turn(p, st, ctx)
    assert ctx.variables["n"] == 2


def test_run_turn_guarda_la_ultima_accion():
    p = prog("n = 1\nmove(1, 0, 1)\ngoto start\n")
    ctx, st = FakeExecContext(), State()
    run_turn(p, st, ctx)
    assert st.last_action is p.instructions[1]        # el move que consumio el turno
    assert st.last_action.name == "move"


def test_run_turn_sin_accion_no_toca_last_action():
    p = prog("loop:\ngoto loop\n")                    # 100 lineas sin accion que consuma turno
    ctx, st = FakeExecContext(), State()
    st.last_action = "intacto"
    run_turn(p, st, ctx)
    assert st.last_action == "intacto"
