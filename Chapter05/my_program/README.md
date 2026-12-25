# Chapter 5: Async Cloud Sync Dashboard

A desktop simulator showing how asynchronous I/O prevents a cloud sync client from sitting idle while waiting on multiple remote microservice responses.

## Concepts Demonstrated

- **Execution models:** Contrasts sequential blocking calls, true CPU parallelism, and cooperative asynchronous concurrency.
- **Coroutines (`async` / `await`):** Functions that pause at `await` during I/O wait so other work can progress.
- **Event loop and tasks:** Schedules concurrent operations with `asyncio.create_task()` inside `asyncio.run()`.
- **Live completion (`asyncio.as_completed`):** Streams each finished job into the UI immediately rather than waiting for the slowest request.
- **Futures, `TaskGroup`, and executors:** Explains how results resolve later, how structured task groups manage errors, and when to pick `ThreadPoolExecutor` (I/O) or `ProcessPoolExecutor` (CPU).
- **UI responsiveness:** Runs the `asyncio` event loop on a background daemon thread and passes messages to Tkinter through a thread-safe `queue.Queue`.

## Requirement

Uses Python standard-library modules only (`asyncio`, `threading`, `queue`, `tkinter`). No extra packages required.

## Run

Run `python main.py` (or `py main.py`) from this directory, set the job count and latency range, and click **Start Sync Batch**.
