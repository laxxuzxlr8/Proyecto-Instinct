"""Motor de turnos: ejecuta el programa de una criatura un turno cada vez.

Recorre las instrucciones desde donde se quedó (state.pc), aplicando las
señales de control que cada una devuelve, hasta que una acción consume el
turno o se alcanza el límite de líneas.
"""
from language.control import Jump, END_TURN

MAX_LINES_PER_TURN = 100


def run_turn(program, state, ctx, max_lines=MAX_LINES_PER_TURN):
    n = len(program.instructions)
    if n == 0:
        return
    lines = 0
    while lines < max_lines:
        instruction = program.instructions[state.pc]
        result = instruction.execute(ctx)
        lines += 1
        if isinstance(result, Jump):
            state.pc = program.labels[result.label]
        elif result is END_TURN:
            state.last_action = instruction
            state.pc += 1
            if state.pc >= n:
                state.pc = program.labels["start"]
            return
        else:  # CONTINUE
            state.pc += 1
            if state.pc >= n:            # llegó al final del archivo
                state.pc = program.labels["start"]
                return                    # el turno termina; el próximo empieza en start
    # alcanzó el límite de líneas sin ejecutar una acción: el turno termina igual
