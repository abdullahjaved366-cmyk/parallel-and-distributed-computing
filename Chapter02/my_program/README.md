# Chapter 2: Threaded Localhost Port and Service Checker

A multithreaded TCP port and service checker restricted to localhost (`127.0.0.1`), ports `1-1024`.

- **`queue.Queue`:** Distributes port numbers to 24 worker threads and uses sentinel values (`None`) for clean shutdown.
- **`threading.Lock`:** Protects shared result updates. Each worker collects its findings locally and acquires the lock once at the end to minimize contention.
- **Service lookup:** Attempts to map open TCP ports to service names using `socket.getservbyport()`.

## Requirement

Uses Python standard-library modules only (no extra packages needed).

## Run

From this directory, run `py main.py` (or `python main.py`).
