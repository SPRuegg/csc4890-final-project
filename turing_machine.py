import argparse
from dataclasses import dataclass
import sys
from typing import Dict, List, Tuple

BLANK = '_'
FIRST = '□'
MARK = 'x'
ACCEPT = 'q_accept'
REJECT = 'q_reject'
INPUT_ALPHABET = ('0', '1', '#')
TAPE_ALPHABET = ('0', '1', '#', MARK, FIRST, BLANK)
STATES = tuple('q' + str(i) for i in range(10)) + (ACCEPT, REJECT)
REQUIRED_INPUTS = ('0#', '01#10', '#10', '0101#1010', '101#101')
DELTA = {
    'q0': {'0': ('q2', FIRST, 'R'), '1': ('q3', FIRST, 'R'), '#': ('q9', '#', 'R')},
    'q1': {'0': ('q2', MARK, 'R'), '1': ('q3', MARK, 'R'), '#': ('q9', '#', 'R'), MARK: ('q1', MARK, 'R')},
    'q2': {'0': ('q2', '0', 'R'), '1': ('q2', '1', 'R'), '#': ('q4', '#', 'R'), MARK: ('q2', MARK, 'R')},
    'q3': {'0': ('q3', '0', 'R'), '1': ('q3', '1', 'R'), '#': ('q5', '#', 'R'), MARK: ('q3', MARK, 'R')},
    'q4': {'0': ('q4', '0', 'R'), '1': ('q4', '1', 'R'), MARK: ('q4', MARK, 'R'), BLANK: ('q6', BLANK, 'L')},
    'q5': {'0': ('q5', '0', 'R'), '1': ('q5', '1', 'R'), MARK: ('q5', MARK, 'R'), BLANK: ('q7', BLANK, 'L')},
    'q6': {'0': ('q8', MARK, 'L'), MARK: ('q6', MARK, 'L')},
    'q7': {'1': ('q8', MARK, 'L'), MARK: ('q7', MARK, 'L')},
    'q8': {'0': ('q8', '0', 'L'), '1': ('q8', '1', 'L'), '#': ('q8', '#', 'L'), MARK: ('q8', MARK, 'L'), FIRST: ('q1', FIRST, 'R')},
    'q9': {MARK: ('q9', MARK, 'R'), BLANK: (ACCEPT, BLANK, 'R')},
}


@dataclass(frozen=True)
class Configuration:
    """An immutable tape snapshot, so later writes cannot alter earlier rows."""
    step: int
    state: str
    head: int
    cells: Tuple[str, ...]


@dataclass(frozen=True)
class Result:
    input_string: str
    outcome: str
    steps: int
    trace: Tuple[Configuration, ...]


class TuringMachine:
    """One-sided tape with cell 0 at the left end and blanks to the right."""

    def __init__(self, input_string: str):
        """
        Check that the input uses only 0, 1, and #, then put it on the tape.
        Start in q0 with the head at cell 0 and no transitions performed.
        """
        if not isinstance(input_string, str) or any(
                symbol not in INPUT_ALPHABET for symbol in input_string):
            raise ValueError('Use only 0, 1, and #, without spaces.')
        self.input_string = input_string
        self.tape: Dict[int, str] = dict(enumerate(input_string))
        self.head = 0
        self.state = 'q0'
        self.steps = 0
        self.rightmost_visited = max(0, len(input_string) - 1)

    def halted(self) -> bool:
        """
        Return True when you reach the accept or reject state, because
        neither state has an outgoing transition.
        """
        return self.state in (ACCEPT, REJECT)

    def snapshot(self) -> Configuration:
        """
        Save the current step, state, head position, and visible tape cells.
        Copy the cells into a tuple so later writes cannot change this row.
        Include a trailing blank so you can see where the input ends.
        """
        end = max(self.rightmost_visited, self.head,
                  len(self.input_string) - 1) + 1
        cells = tuple(self.tape.get(i, BLANK) for i in range(end + 1))
        return Configuration(self.steps, self.state, self.head, cells)

    def step(self) -> Configuration:
        """
        Read the cell under the head and look up its transition in DELTA.
        Write the new symbol, move the head, and update the state and step.
        A missing entry preserves the symbol, moves right, and rejects.
        Return a snapshot of the resulting configuration.
        """
        if self.halted():
            raise RuntimeError('The machine has already halted.')
        scanned = self.tape.get(self.head, BLANK)
        next_state, written, direction = DELTA[self.state].get(
            scanned, (REJECT, scanned, 'R'))
        if written == BLANK:
            self.tape.pop(self.head, None)
        else:
            self.tape[self.head] = written
        self.head = max(0, self.head - 1) if direction == 'L' else self.head + 1
        self.rightmost_visited = max(self.rightmost_visited, self.head)
        self.state = next_state
        self.steps += 1
        return self.snapshot()


def run(input_string: str) -> Result:
    """
    Run the machine until you reach the accept or reject state.
    Keep every configuration, including step 0 and the halting step,
    so you can follow the complete run in the output.
    """
    machine = TuringMachine(input_string)
    trace: List[Configuration] = [machine.snapshot()]
    while not machine.halted():
        trace.append(machine.step())
    outcome = 'ACCEPT' if machine.state == ACCEPT else 'REJECT'
    return Result(input_string, outcome, machine.steps, tuple(trace))


def format_trace(result: Result) -> str:
    """
    Build the output for one run, including its input, result, and symbol key.
    Add a row for every saved configuration so you can see the full trace.
    """
    visible_input = result.input_string if result.input_string else '(empty string)'
    lines = [
        'Input: {}'.format(visible_input),
        'Result: {}   Transitions: {}'.format(result.outcome, result.steps),
        'Blank: _   First-position marker: □   Processed symbol: x',
        'Head positions start at 0. Brackets mark the cell under the head.',
        '',
        '{:>4}  {:<8}  {:>4}  {}'.format('Step', 'State', 'Head', 'Tape'),
        '-' * 76,
    ]
    lines.extend(format_row(row) for row in result.trace)
    return '\n'.join(lines) + '\n'


def format_row(row: Configuration) -> str:
    """
    Format one row with the step, state, head position, and tape.
    Put brackets around the symbol under the head so you can locate it.
    """
    tape = ''.join('[{}]'.format(symbol) if i == row.head else
                   ' {} '.format(symbol) for i, symbol in enumerate(row.cells))
    return '{:>4}  {:<8}  {:>4}  {}'.format(
        row.step, row.state, row.head, tape.rstrip())


def main(argv=None) -> int:
    """
    Read either --demo or --input from the command line.
    Demo prints the five required runs. Custom-input mode prints your run
    and lets you enter another string when you are using a terminal.
    Press Enter for the empty string, or type q to end the session.
    """
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--demo', action='store_true', help='run the five required inputs')
    mode.add_argument('--input', dest='input_string', help='run your own string, such as "01#10"')
    args = parser.parse_args(argv)

    if args.demo:
        for index, text in enumerate(REQUIRED_INPUTS):
            if index:
                print('\n' + '=' * 76 + '\n')
            print(format_trace(run(text)), end='')
        return 0

    text = args.input_string
    while True:
        try:
            print(format_trace(run(text)), end='')
        except ValueError as error:
            print(error, file=sys.stderr)
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            break
        try:
            text = input('\nNext input (0, 1, #; Enter = empty string; q = quit): ')
        except EOFError:
            break
        if text == 'q':
            break
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit('\nStopped by the user.')
