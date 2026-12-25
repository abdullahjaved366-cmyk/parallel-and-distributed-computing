"""Real MPI collective communication demo.

Run with:
    mpiexec -n 4 python mpi_weather_analytics.py
"""

from mpi4py import MPI


def main():
    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    size = comm.Get_size()

    if rank == 0:
        calibration_offset = 1.5
        base_readings = [18.0, 24.0, 30.0, 21.0]
        readings = [
            base_readings[i] if i < len(base_readings) else 20.0 + (i * 2.5)
            for i in range(size)
        ]
    else:
        calibration_offset = None
        readings = None

    # Collective 1: Broadcast calibration offset to every rank
    offset = comm.bcast(calibration_offset, root=0)

    # Collective 2: Scatter one reading to each rank
    local_c = comm.scatter(readings, root=0)

    # Local SPMD computation
    calibrated_c = round(local_c + offset, 2)
    local_f = round((calibrated_c * 9.0 / 5.0) + 32.0, 2)

    # Collective 3: Gather converted readings at root
    gathered_f = comm.gather(local_f, root=0)

    # Collective 4: Reduce summary metrics at root
    total_c = comm.reduce(calibrated_c, op=MPI.SUM, root=0)
    max_c = comm.reduce(calibrated_c, op=MPI.MAX, root=0)
    min_c = comm.reduce(calibrated_c, op=MPI.MIN, root=0)

    # Collective 5: Synchronize before root prints final summary
    comm.Barrier()

    if rank == 0:
        avg_c = round(total_c / size, 2)
        print(f"Processes: {size} | Calibration offset: +{offset} C")
        print(f"Raw readings (C): {readings}")
        print(f"Gathered (F): {gathered_f}")
        print(f"Reduced (C) -> min={min_c}, max={max_c}, avg={avg_c}")


if __name__ == "__main__":
    main()
