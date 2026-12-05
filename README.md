# CSC 4890 Final Project — Shane Ruegg

Requires Python 3.8 or later (https://www.python.org/downloads/).
No extra packages are needed. Open a terminal in this folder.

```bash
# Run the five required strings:
  python3 turing_machine.py --demo

# Run your own string:
  python3 turing_machine.py --input "01#10"
```

`--input` mode lets you enter another string after each run.
Use only 0, 1, and #. Press Enter for the empty string, or type q to quit.
On Windows, replace python3 with py -3.

Each row shows the state, tape, and head position, starting at step 0.
Brackets mark the head; _ is blank, □ marks the first position, and x marks
processed symbols. The Word report contains the design and required captures.
