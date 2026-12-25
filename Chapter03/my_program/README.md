# Chapter 3: Parallel Log Analyzer

A command-line batch log analyzer demonstrating process-based parallelism with Python's `multiprocessing.Process` and `multiprocessing.Queue`. It scans `.log` and `.txt` files across separate worker processes, counts `INFO`, `WARNING`, and `ERROR` entries, and saves summary reports in a `reports` subfolder.

## Requirement

Uses only the Python standard library (no extra packages needed).

## Run

From this directory, run `py main.py` (or `python main.py`). Press Enter to test with the included `sample_logs` folder, or enter a path containing `.log`/`.txt` files.

On small batches, process startup overhead can take longer than the file scanning itself.
