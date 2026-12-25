# Chapter 4: Distributed Weather Station Analytics

A coordinator distributes hourly temperature readings (in Celsius) to worker ranks, applies a shared calibration offset, converts each reading to Fahrenheit, gathers results at rank 0, and reduces summary statistics.

## Concepts Covered

- **Distributed memory & SPMD:** Independent processes identified by `rank` inside `MPI.COMM_WORLD` of size `size`.
- **Broadcast (`bcast`):** Root (rank 0) sends the same calibration offset to all ranks.
- **Scatter / Gather:** Root sends one reading per rank and collects converted Fahrenheit outputs back at root.
- **Reduce:** Combines calibrated Celsius values across ranks (`SUM`, `MAX`, `MIN`) to compute summary metrics.
- **Barrier:** Synchronizes all ranks before root prints the final report.
- **Point-to-point & overhead awareness:** Contrasts collective helpers with manual `send()`/`recv()`, deadlock risk, and message latency.

## GUI Simulator (no extra packages needed)

Run: `python main.py`

`main.py` uses Python's built-in `tkinter` module to simulate MPI collective operations visually in a single process. It is a local simulator, not an MPI runtime.

## Actual MPI Program (optional)

`mpi_weather_analytics.py` runs real multi-process MPI code via `mpi4py`:

1. Install an MPI implementation for Windows (for example, Microsoft MPI) and verify `mpiexec` is available.
2. Install `mpi4py`: `python -m pip install mpi4py`
3. Launch with 4 processes (or any count >= 1): `mpiexec -n 4 python mpi_weather_analytics.py`

Expected output for 4 processes: raw readings `[18.0, 24.0, 30.0, 21.0]`, offset `+1.5 C`, gathered Fahrenheit `[67.1, 77.9, 88.7, 72.5]`, reduced Celsius `min=19.5, max=31.5, avg=24.75`.
