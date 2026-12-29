# The maths sandbox

Students and language models both send maths to the server to be worked out. That is risky: the usual way to read a formula with
SymPy (`sympify` or `parse_expr`) ends in Python's `eval`, which can run any code. Open Tutor doesn't use either.

## The layers

1. **A small grammar** (`mathparse.py`). Text becomes a tree of numbers, names and listed operations. Attributes, strings, imports,
   comparisons and unknown functions can't be written in it. Text over 400 characters or nested over 25 deep is refused.
2. **A builder** (`mathworker.py`). It turns the tree into SymPy objects, using only listed operations. It checks sizes
   *before* computing: whole numbers up to 4000 bits, powers up to 200, matrices up to 6 by 6.
3. **A separate process.** It starts for one check, in an empty folder, without your environment variables, so it can't
   see an API key. It is stopped after 10 seconds. At most two run at once.
4. **System limits**, on Linux and macOS: 6 seconds of processor time, 1 GB of memory, no writing to files.

`tests/test_sandbox.py` sends it code, number bombs, deep nesting and trees the parser would never make.

## What it doesn't do

- **Windows has no system limits here**, only the size checks and the 10-second stop. macOS may ignore the memory limit.
- The process runs as your user and isn't cut off from the network or from reading files. Layers 1 and 2 are what stop code from
  running. If someone found a bug in SymPy that ran code from plain numbers and symbols, layer 3 wouldn't contain it.
- Formulas are compared at eight fixed points, not proved equal. Two formulas that differ only elsewhere, or by less than one part in a
  billion, count as equal.
- A course file is only text, but it does decide what counts as right. Read a course before you trust it.
- There is no login and no limit on requests. The app is meant for one person on one computer.
