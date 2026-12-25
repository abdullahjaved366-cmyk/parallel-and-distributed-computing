import tkinter as tk
from tkinter import messagebox, ttk

BG_COLOR = "#f4f6f5"
HEADER_BG = "#1f3a32"
ACCENT_GREEN = "#2d6a4f"
ACCENT_AMBER = "#d97706"
CARD_BG = "#ffffff"
TEXT_MUTED = "#4b5563"


class WeatherMPIApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chapter 4 | Distributed Weather Analytics (MPI Simulator)")
        self.root.geometry("1040x690")
        self.root.minsize(840, 580)
        self.root.configure(bg=BG_COLOR)
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=HEADER_BG, padx=24, pady=18)
        header.pack(fill="x")
        tk.Label(
            header,
            text="DISTRIBUTED WEATHER STATION ANALYTICS",
            font=("Segoe UI", 18, "bold"),
            fg="#ffffff",
            bg=HEADER_BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Chapter 4 - Message Passing Interface (MPI) Collective Simulator",
            font=("Segoe UI", 10),
            fg="#cce3dc",
            bg=HEADER_BG,
        ).pack(anchor="w", pady=(4, 0))

        content = tk.Frame(self.root, bg=BG_COLOR, padx=20, pady=16)
        content.pack(fill="both", expand=True)

        ctrl = tk.Frame(content, bg=CARD_BG, padx=16, pady=14)
        ctrl.pack(fill="x")

        tk.Label(
            ctrl,
            text="Simulation Parameters",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 8))

        tk.Label(ctrl, text="Readings in C (comma-separated)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=0, sticky="w"
        )
        self.readings_var = tk.StringVar(value="18, 24, 30, 21")
        ttk.Entry(ctrl, textvariable=self.readings_var, width=28).grid(row=2, column=0, pady=4, sticky="w")

        tk.Label(ctrl, text="Ranks (1-16)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=1, sticky="w", padx=(14, 0)
        )
        self.workers_var = tk.StringVar(value="4")
        ttk.Entry(ctrl, textvariable=self.workers_var, width=8).grid(
            row=2, column=1, padx=(14, 0), sticky="w"
        )

        tk.Label(ctrl, text="Offset (C)", bg=CARD_BG, fg=TEXT_MUTED).grid(
            row=1, column=2, sticky="w", padx=(14, 0)
        )
        self.offset_var = tk.StringVar(value="1.5")
        ttk.Entry(ctrl, textvariable=self.offset_var, width=8).grid(
            row=2, column=2, padx=(14, 0), sticky="w"
        )

        tk.Button(
            ctrl,
            text="Scatter -> Compute -> Gather + Reduce",
            command=self.run_pipeline,
            bg=ACCENT_GREEN,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=8,
        ).grid(row=2, column=3, padx=(18, 8))

        tk.Button(
            ctrl,
            text="Broadcast Offset",
            command=self.run_broadcast,
            bg=ACCENT_AMBER,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=8,
        ).grid(row=2, column=4, padx=4)

        status_bar = tk.Frame(content, bg=BG_COLOR)
        status_bar.pack(fill="x", pady=10)
        self.status_label = tk.Label(
            status_bar,
            text="Enter readings, rank count, and calibration offset, then run a simulation.",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        )
        self.status_label.pack(anchor="w")

        main_pane = tk.Frame(content, bg=BG_COLOR)
        main_pane.pack(fill="both", expand=True)

        left_panel = tk.Frame(main_pane, bg=CARD_BG, padx=14, pady=12)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 12))

        tk.Label(
            left_panel,
            text="Rank Execution Table",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w", pady=(0, 8))

        columns = ("rank", "scattered", "local_work", "result")
        self.table = ttk.Treeview(left_panel, columns=columns, show="headings")
        col_setup = [
            ("rank", "Rank", 80),
            ("scattered", "Scattered (C)", 120),
            ("local_work", "Calibrated (C)", 170),
            ("result", "Result (F)", 120),
        ]
        for col_id, title, width in col_setup:
            self.table.heading(col_id, text=title)
            self.table.column(col_id, width=width, anchor="center")
        self.table.pack(fill="both", expand=True)

        self.reduce_label = tk.Label(
            left_panel,
            text="Reduce Summary (Rank 0): run Scatter -> Compute -> Gather + Reduce.",
            bg=CARD_BG,
            fg=ACCENT_GREEN,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.reduce_label.pack(fill="x", pady=(10, 0))

        right_panel = tk.Frame(main_pane, bg=CARD_BG, padx=16, pady=14, width=300)
        right_panel.pack(side="right", fill="y")
        right_panel.pack_propagate(False)

        tk.Label(
            right_panel,
            text="MPI Quick Reference",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w")

        concepts = [
            ("COMM_WORLD / Rank", "Each process gets a unique rank from 0 to size - 1."),
            ("Broadcast (bcast)", "Root copies one shared value (e.g., offset) to every rank."),
            ("Scatter / Gather", "Splits distinct inputs across ranks and collects results back at root."),
            ("Reduce (SUM/MIN/MAX)", "Aggregates local values from all ranks into summary metrics at root."),
            ("Barrier", "Holds all ranks until every process reaches the same sync point."),
            ("Deadlock Note", "Mismatched send/recv order or missing collective calls can stall ranks."),
        ]
        for term, explanation in concepts:
            tk.Label(
                right_panel,
                text=term,
                font=("Segoe UI", 10, "bold"),
                bg=CARD_BG,
                fg=ACCENT_GREEN,
            ).pack(anchor="w", pady=(10, 0))
            tk.Label(
                right_panel,
                text=explanation,
                wraplength=260,
                justify="left",
                bg=CARD_BG,
                fg=TEXT_MUTED,
            ).pack(anchor="w")

        tk.Label(
            content,
            text="Note: Local MPI behavior simulator only. Real mpi4py code is in mpi_weather_analytics.py.",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(8, 0))

    def _clear_table(self):
        for item in self.table.get_children():
            self.table.delete(item)

    def _parse_count_and_offset(self):
        workers = int(self.workers_var.get().strip())
        offset = float(self.offset_var.get().strip())
        if workers < 1 or workers > 16:
            raise ValueError("Rank count must be between 1 and 16.")
        return workers, offset

    def run_pipeline(self):
        try:
            workers, offset = self._parse_count_and_offset()
            raw_parts = [p.strip() for p in self.readings_var.get().split(",") if p.strip()]
            readings = [float(p) for p in raw_parts]
            if len(readings) != workers:
                messagebox.showerror(
                    "Input mismatch",
                    f"Provide exactly {workers} temperature reading(s) to match rank count.",
                )
                return
        except ValueError as err:
            messagebox.showerror("Invalid input", str(err))
            return

        self._clear_table()
        calibrated_all = []
        fahrenheit_all = []

        for rank, raw_c in enumerate(readings):
            calibrated_c = round(raw_c + offset, 2)
            local_f = round((calibrated_c * 9.0 / 5.0) + 32.0, 2)
            calibrated_all.append(calibrated_c)
            fahrenheit_all.append(local_f)
            self.table.insert(
                "",
                "end",
                values=(
                    f"Rank {rank}",
                    f"{raw_c:.1f} C",
                    f"{raw_c:.1f} + {offset:+.1f} = {calibrated_c:.1f} C",
                    f"{local_f:.1f} F",
                ),
            )

        min_c = min(calibrated_all)
        max_c = max(calibrated_all)
        total_c = round(sum(calibrated_all), 2)
        avg_c = round(total_c / workers, 2)

        self.status_label.config(text=f"Gather at rank 0 (F): {fahrenheit_all}")
        self.reduce_label.config(
            text=(
                f"Reduce (C) at Rank 0 -> sum={total_c:.2f}, "
                f"min={min_c:.2f}, max={max_c:.2f}, avg={avg_c:.2f}"
            )
        )

    def run_broadcast(self):
        try:
            workers, offset = self._parse_count_and_offset()
        except ValueError as err:
            messagebox.showerror("Invalid input", str(err))
            return

        self._clear_table()
        for rank in range(workers):
            self.table.insert(
                "",
                "end",
                values=(f"Rank {rank}", "-", f"Bcast({offset:+.1f} C)", f"{offset:+.1f} C"),
            )

        self.status_label.config(
            text=f"Root (rank 0) broadcast calibration offset {offset:+.1f} C to all {workers} rank(s)."
        )
        self.reduce_label.config(
            text="Reduce Summary (Rank 0): not executed during broadcast-only step."
        )


def main():
    root = tk.Tk()
    WeatherMPIApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
