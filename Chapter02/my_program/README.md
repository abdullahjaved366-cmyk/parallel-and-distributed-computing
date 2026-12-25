# Chapter 02 - Thread-Based Parallelism and Synchronization

This folder adds an original multithreading example alongside the Chapter 2 synchronization scripts (such as `Barrier.py`, `Condition.py`, `Event.py`, and thread/lock demos).

## Custom Example: `parking_semaphore_demo.py`

Simulates **6 vehicles sharing 2 parking spots** concurrently using Python's `threading` module:

- **`threading.BoundedSemaphore(2)`:** Allows at most 2 vehicles to occupy parking spots at the same time; waiting threads proceed automatically when a spot frees up.
- **`threading.Lock()`:** Coordinates console output so status messages from different threads do not overlap.
- **`with` context managers:** Acquire and safely release both the semaphore and the lock automatically.
- **`threading.Thread()` and `join()`:** Launch one thread per vehicle and wait for all threads to complete before reporting total elapsed time.

**Purpose:** Show how semaphores limit concurrent access to a scarce shared resource while locks keep shared output clean.
