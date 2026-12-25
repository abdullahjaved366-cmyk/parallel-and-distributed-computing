import threading
import time

# Limit concurrent access to 2 parking spots at a time
parking_spots = threading.BoundedSemaphore(2)
log_lock = threading.Lock()


def park_vehicle(vehicle_id, duration):
    with log_lock:
        print(f"{vehicle_id} arrived and is waiting for a parking spot.")

    with parking_spots:
        with log_lock:
            print(f"{vehicle_id} parked.")
        time.sleep(duration)
        with log_lock:
            print(f"{vehicle_id} left the parking spot.")


vehicles = [
    ("Car-1", 1.5),
    ("Car-2", 2.0),
    ("Car-3", 1.0),
    ("Car-4", 1.5),
    ("Car-5", 1.0),
    ("Car-6", 2.0),
]

threads = []
start = time.perf_counter()

for vehicle_id, duration in vehicles:
    t = threading.Thread(target=park_vehicle, args=(vehicle_id, duration))
    threads.append(t)
    t.start()

for t in threads:
    t.join()

elapsed = time.perf_counter() - start
print(f"All {len(vehicles)} vehicles finished in {elapsed:.2f} seconds.")
