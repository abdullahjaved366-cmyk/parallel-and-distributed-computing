import asyncio
import random
import threading
import time
import tkinter as tk
from queue import Empty, Queue
from tkinter import ttk

BG_COLOR = "#f1f5f9"
HEADER_BG = "#1e293b"
ACCENT_INDIGO = "#4338ca"
ACCENT_EMERALD = "#059669"
ACCENT_RED = "#dc2626"
CARD_BG = "#ffffff"
TEXT_MUTED = "#475569"

SERVICES = (
    "auth-api",
    "catalog-db",
    "pricing-svc",
    "cart-cache",
    "payment-gw",
    "shipping-api",
    "notify-bus",
    "search-idx",
)


async def fetch_endpoint(job_id, service_name, delay):
    await asyncio.sleep(delay)
    return (job_id, service_name, round(delay, 2), "Synced")


async def execute_batch(job_count, event_queue, min_wait, max_wait):
    tasks = []
    for i in range(1, job_count + 1):
        service = SERVICES[(i - 1) % len(SERVICES)]
        delay = random.uniform(min_wait, max_wait)
        tasks.append(asyncio.create_task(fetch_endpoint(i, service, delay)))

    total_wait = 0.0
    completed = 0
    started = time.perf_counter()

    for pending in asyncio.as_completed(tasks):
        result = await pending
        total_wait += result[2]
        completed += 1
        event_queue.put(("item", result, completed, job_count))

    elapsed = time.perf_counter() - started
    event_queue.put(("done", completed, elapsed, total_wait))


class AsyncSyncApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chapter 5 | Async Cloud Sync Dashboard")
        self.root.geometry("1080x740")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG_COLOR)

        self.event_queue = Queue()
        self.running = False

        self._build_ui()
        self._poll_events()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=HEADER_BG, padx=24, pady=18)
        header.pack(fill="x")
        tk.Label(
            header,
            text="ASYNC CLOUD SYNC DASHBOARD",
            font=("Segoe UI", 19, "bold"),
            fg="#ffffff",
            bg=HEADER_BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Chapter 5 - asyncio coroutines, tasks, live completion, and event loops",
            font=("Segoe UI", 10),
            fg="#cbd5e1",
            bg=HEADER_BG,
        ).pack(anchor="w", pady=(4, 0))

        body = tk.Frame(self.root, bg=BG_COLOR, padx=20, pady=16)
        body.pack(fill="both", expand=True)

        controls = tk.Frame(body, bg=CARD_BG, padx=16, pady=14)
        controls.pack(fill="x")

        tk.Label(
            controls,
            text="Simulate concurrent microservice sync calls",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 8))

        tk.Label(controls, text="Jobs (1-100)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=0, sticky="w"
        )
        self.count_var = tk.StringVar(value="12")
        ttk.Entry(controls, textvariable=self.count_var, width=10).grid(
            row=2, column=0, pady=4, sticky="w"
        )

        tk.Label(controls, text="Min Wait (s)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=1, sticky="w", padx=(14, 0)
        )
        self.min_var = tk.StringVar(value="0.3")
        ttk.Entry(controls, textvariable=self.min_var, width=8).grid(
            row=2, column=1, padx=(14, 0), sticky="w"
        )

        tk.Label(controls, text="Max Wait (s)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=2, sticky="w", padx=(14, 0)
        )
        self.max_var = tk.StringVar(value="1.8")
        ttk.Entry(controls, textvariable=self.max_var, width=8).grid(
            row=2, column=2, padx=(14, 0), sticky="w"
        )

        self.start_btn = tk.Button(
            controls,
            text="Start Sync Batch",
            command=self.start_batch,
            bg=ACCENT_INDIGO,
            fg="#ffffff",
            relief="flat",
            padx=16,
            pady=8,
        )
        self.start_btn.grid(row=2, column=3, padx=(20, 12))

        self.state_label = tk.Label(
            controls,
            text="READY",
            bg=CARD_BG,
            fg=ACCENT_EMERALD,
            font=("Segoe UI", 11, "bold"),
        )
        self.state_label.grid(row=2, column=4, padx=8)

        self.progress = ttk.Progressbar(body, mode="determinate")
        self.progress.pack(fill="x", pady=(10, 4))

        self.summary_label = tk.Label(
            body,
            text="Jobs wait on simulated network I/O without blocking the UI or event loop.",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        )
        self.summary_label.pack(anchor="w", pady=(2, 10))

        mid = tk.Frame(body, bg=BG_COLOR)
        mid.pack(fill="both", expand=True)

        left = tk.Frame(mid, bg=CARD_BG, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        tk.Label(
            left,
            text="Live Completion Order (fastest finishes first)",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w", pady=(0, 8))

        self.table = ttk.Treeview(
            left, columns=("job", "service", "wait", "status"), show="headings"
        )
        col_setup = [
            ("job", "Job ID", 80),
            ("service", "Service", 160),
            ("wait", "I/O Wait (s)", 110),
            ("status", "Status", 120),
        ]
        for col_id, title, width in col_setup:
            self.table.heading(col_id, text=title)
            self.table.column(col_id, width=width, anchor="center")
        self.table.pack(fill="both", expand=True)

        right = tk.Frame(mid, bg=CARD_BG, padx=14, pady=12, width=295)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        tk.Label(
            right,
            text="Async Concepts",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w")

        concepts = [
            ("Coroutine", "Defined with async def; pauses at await and resumes when ready."),
            ("Event Loop", "Schedules ready coroutines cooperatively on a single thread."),
            ("Task / as_completed", "Wraps coroutines and yields each result as soon as it finishes."),
            ("Future", "Placeholder object holding a value computed later."),
            ("TaskGroup", "Structured concurrency container that handles group completion and errors."),
            ("Executors", "Use threads for blocking I/O and processes for CPU-heavy work."),
        ]
        for title, desc in concepts:
            tk.Label(
                right,
                text=title,
                font=("Segoe UI", 9, "bold"),
                bg=CARD_BG,
                fg=ACCENT_INDIGO,
            ).pack(anchor="w", pady=(8, 0))
            tk.Label(
                right,
                text=desc,
                wraplength=260,
                justify="left",
                font=("Segoe UI", 9),
                bg=CARD_BG,
                fg=TEXT_MUTED,
            ).pack(anchor="w")

        tk.Label(
            body,
            text="asyncio.run() executes on a daemon thread so Tkinter stays responsive while syncing.",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(8, 0))

    def _clear_table(self):
        for row in self.table.get_children():
            self.table.delete(row)

    def start_batch(self):
        if self.running:
            return

        try:
            count = int(self.count_var.get().strip())
            min_wait = float(self.min_var.get().strip())
            max_wait = float(self.max_var.get().strip())
        except ValueError:
            self.summary_label.config(text="Enter a whole job count and numeric wait limits.")
            return

        if not 1 <= count <= 100:
            self.summary_label.config(text="Choose between 1 and 100 jobs.")
            return
        if not (0.1 <= min_wait <= max_wait <= 5.0):
            self.summary_label.config(text="Ensure 0.1 <= Min Wait <= Max Wait <= 5.0 seconds.")
            return

        self._clear_table()
        self.progress["maximum"] = count
        self.progress["value"] = 0
        self.running = True
        self.start_btn.config(state="disabled")
        self.state_label.config(text="RUNNING", fg=ACCENT_INDIGO)
        self.summary_label.config(text=f"Running {count} async sync job(s) concurrently...")

        def worker():
            try:
                asyncio.run(execute_batch(count, self.event_queue, min_wait, max_wait))
            except Exception as exc:
                self.event_queue.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self):
        while True:
            try:
                message = self.event_queue.get_nowait()
            except Empty:
                break

            kind = message[0]
            if kind == "item":
                _, result, done_count, total = message
                job_id, service, wait, status = result
                self.table.insert(
                    "", "end", values=(f"#{job_id}", service, f"{wait:.2f}", status)
                )
                self.progress["value"] = done_count
                self.summary_label.config(
                    text=f"Completed {done_count} of {total} job(s)..."
                )
            elif kind == "done":
                _, total, elapsed, seq_est = message
                overlap = (seq_est / elapsed) if elapsed > 0 else 1.0
                self.summary_label.config(
                    text=(
                        f"{total} jobs finished in {elapsed:.2f}s "
                        f"(~{seq_est:.2f}s sequential, {overlap:.1f}x wait overlap). "
                        "Async overlaps I/O wait; CPU-bound tasks still need processes."
                    )
                )
                self.state_label.config(text="COMPLETE", fg=ACCENT_EMERALD)
                self.start_btn.config(state="normal")
                self.running = False
            elif kind == "error":
                _, error_text = message
                self.summary_label.config(text=f"Error: {error_text}")
                self.state_label.config(text="ERROR", fg=ACCENT_RED)
                self.start_btn.config(state="normal")
                self.running = False

        self.root.after(50, self._poll_events)


def main():
    root = tk.Tk()
    AsyncSyncApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
