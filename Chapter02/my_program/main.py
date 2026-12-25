import socket
import threading
from queue import Queue
from time import perf_counter

TARGET_HOST = "127.0.0.1"
PORT_RANGE = (1, 1024)
THREAD_COUNT = 24
CONNECT_TIMEOUT = 0.1
SENTINEL = None


def lookup_service(port):
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "unknown"


def check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(CONNECT_TIMEOUT)
        return sock.connect_ex((TARGET_HOST, port)) == 0


def worker(task_queue, open_services, stats, lock):
    checked = 0
    found = []

    while True:
        port = task_queue.get()
        try:
            if port is SENTINEL:
                break

            try:
                is_open = check_port(port)
            except OSError:
                is_open = False

            checked += 1
            if is_open:
                found.append((port, lookup_service(port)))
        finally:
            task_queue.task_done()

    with lock:
        open_services.extend(found)
        stats["total_checked"] += checked
        stats["per_thread"][threading.current_thread().name] = checked


def run_scan(host, start_port, end_port, num_threads):
    total_ports = end_port - start_port + 1
    actual_threads = max(1, min(num_threads, total_ports))

    task_queue = Queue()
    for port in range(start_port, end_port + 1):
        task_queue.put(port)
    for _ in range(actual_threads):
        task_queue.put(SENTINEL)

    open_services = []
    stats = {"total_checked": 0, "per_thread": {}}
    lock = threading.Lock()

    threads = [
        threading.Thread(
            target=worker,
            args=(task_queue, open_services, stats, lock),
            name=f"worker-{idx + 1}",
        )
        for idx in range(actual_threads)
    ]

    started = perf_counter()
    for thread in threads:
        thread.start()

    task_queue.join()
    for thread in threads:
        thread.join()
    duration = perf_counter() - started

    open_services.sort(key=lambda item: item[0])
    return open_services, stats, actual_threads, duration


def main():
    start_port, end_port = PORT_RANGE
    open_services, stats, actual_threads, duration = run_scan(
        TARGET_HOST, start_port, end_port, THREAD_COUNT
    )

    print(
        f"Host: {TARGET_HOST} | Ports: {start_port}-{end_port} | "
        f"Threads: {actual_threads}"
    )
    print(f"Ports checked: {stats['total_checked']}")

    if open_services:
        print("Open TCP ports:")
        for port, service in open_services:
            print(f"  - Port {port} ({service})")
    else:
        print("Open TCP ports: none detected")

    busy_counts = stats["per_thread"].values()
    if busy_counts:
        print(f"Work per thread: min={min(busy_counts)}, max={max(busy_counts)}")
    print(f"Completed in {duration:.3f} seconds.")


if __name__ == "__main__":
    main()
