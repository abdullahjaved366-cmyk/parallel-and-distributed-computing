from collections import Counter
import multiprocessing as mp
import os
from pathlib import Path
from time import perf_counter

SUPPORTED_EXTENSIONS = {".log", ".txt"}
LEVELS = ("INFO", "WARNING", "ERROR")


def analyze_log_file(input_path, output_folder):
    source_path = Path(input_path)
    report_path = Path(output_folder) / f"{source_path.stem}_report.txt"

    try:
        lines = source_path.read_text(encoding="utf-8").splitlines()
        counts = Counter()

        for line in lines:
            upper_line = line.upper()
            for level in LEVELS:
                if f"[{level}]" in upper_line:
                    counts[level] += 1

        report_lines = [
            f"Log File: {source_path.name}",
            f"Total Lines: {len(lines)}",
            f"INFO: {counts['INFO']}",
            f"WARNING: {counts['WARNING']}",
            f"ERROR: {counts['ERROR']}",
        ]
        report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

        return {
            "status": "processed",
            "file": source_path.name,
            "report": report_path.name,
            "pid": os.getpid(),
            "lines": len(lines),
            "errors": counts["ERROR"],
        }
    except (OSError, UnicodeDecodeError) as error:
        return {
            "status": "skipped",
            "file": source_path.name,
            "error": str(error),
            "pid": os.getpid(),
        }


def worker_loop(task_queue, result_queue, output_folder):
    while True:
        file_path = task_queue.get()
        if file_path is None:
            break
        result = analyze_log_file(file_path, output_folder)
        result_queue.put(result)


def main():
    default_folder = Path(__file__).resolve().parent / "sample_logs"
    folder_text = input(
        f"Enter log folder path (press Enter for {default_folder}): "
    ).strip().strip('"')
    input_folder = Path(folder_text) if folder_text else default_folder

    if not input_folder.is_dir():
        print("That folder does not exist.")
        return

    log_paths = sorted(
        path
        for path in input_folder.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not log_paths:
        print("No supported log files (.log, .txt) found.")
        return

    output_folder = input_folder / "reports"
    output_folder.mkdir(exist_ok=True)

    worker_count = min(len(log_paths), os.cpu_count() or 1)
    print(f"Analyzing {len(log_paths)} file(s) with {worker_count} process(es).")

    task_queue = mp.Queue()
    result_queue = mp.Queue()

    for path in log_paths:
        task_queue.put(str(path))
    for _ in range(worker_count):
        task_queue.put(None)

    start_time = perf_counter()

    processes = [
        mp.Process(
            target=worker_loop,
            args=(task_queue, result_queue, str(output_folder)),
        )
        for _ in range(worker_count)
    ]

    for process in processes:
        process.start()

    results = [result_queue.get() for _ in range(len(log_paths))]

    for process in processes:
        process.join()

    elapsed_time = perf_counter() - start_time

    for result in sorted(results, key=lambda item: item["file"]):
        if result["status"] == "processed":
            print(
                f"PID {result['pid']} | Processed: {result['file']} -> "
                f"{result['report']} (lines={result['lines']}, errors={result['errors']})"
            )
        else:
            print(
                f"PID {result['pid']} | Skipped: {result['file']} ({result['error']})"
            )

    print(f"Finished in {elapsed_time:.3f} seconds.")
    print(f"Output folder: {output_folder}")


if __name__ == "__main__":
    main()
