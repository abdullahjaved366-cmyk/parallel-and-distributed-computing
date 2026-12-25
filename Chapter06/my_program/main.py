import json
import socket
import threading
import time
import tkinter as tk
from queue import Empty, Queue
from tkinter import messagebox, ttk

BG_COLOR = "#eef2f4"
HEADER_BG = "#16242d"
ACCENT_TEAL = "#0f766e"
ACCENT_BLUE = "#1d4ed8"
ACCENT_AMBER = "#b45309"
ACCENT_RED = "#b91c1c"
CARD_BG = "#ffffff"
LOG_BG = "#f8fafc"
TEXT_DARK = "#0f172a"
TEXT_MUTED = "#475569"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 6060
MAX_FRAME_BYTES = 65536
TAX_RATE = 0.08


def recv_json_line(conn):
    chunks = []
    total = 0
    while total < MAX_FRAME_BYTES:
        data = conn.recv(4096)
        if not data:
            break
        newline_idx = data.find(b"\n")
        if newline_idx != -1:
            chunks.append(data[:newline_idx])
            break
        chunks.append(data)
        total += len(data)
    raw = b"".join(chunks).decode("utf-8").strip()
    if not raw:
        raise ValueError("Empty request received.")
    return json.loads(raw)


def send_json_line(conn, payload):
    conn.sendall((json.dumps(payload) + "\n").encode("utf-8"))


class OrderServiceLogic:
    """Business logic layer separated from socket I/O and UI."""

    def __init__(self):
        self._lock = threading.Lock()
        self._orders = []
        self._requests = 0
        self._started_at = time.monotonic()

    def process(self, request):
        action = str(request.get("action", "")).strip().lower()
        with self._lock:
            self._requests += 1
            req_num = self._requests

            if action == "ping":
                return {
                    "ok": True,
                    "action": "ping",
                    "request_id": req_num,
                    "uptime_s": round(time.monotonic() - self._started_at, 2),
                    "stored_orders": len(self._orders),
                    "server_time": time.strftime("%H:%M:%S"),
                }

            if action == "quote":
                qty = int(request.get("qty", 1))
                unit_price = float(request.get("unit_price", 0.0))
                if qty < 1 or unit_price < 0:
                    raise ValueError("Quantity must be >= 1 and price >= 0.")
                subtotal = round(qty * unit_price, 2)
                tax = round(subtotal * TAX_RATE, 2)
                return {
                    "ok": True,
                    "action": "quote",
                    "request_id": req_num,
                    "item": str(request.get("item", "Unnamed item")).strip() or "Unnamed item",
                    "subtotal": subtotal,
                    "tax": tax,
                    "total": round(subtotal + tax, 2),
                }

            if action == "submit_order":
                item = str(request.get("item", "Unnamed item")).strip() or "Unnamed item"
                qty = int(request.get("qty", 1))
                unit_price = float(request.get("unit_price", 0.0))
                if qty < 1 or unit_price < 0:
                    raise ValueError("Quantity must be >= 1 and price >= 0.")
                subtotal = round(qty * unit_price, 2)
                total = round(subtotal * (1.0 + TAX_RATE), 2)
                order_id = f"ORD-{len(self._orders) + 1001}"
                order = {
                    "order_id": order_id,
                    "item": item,
                    "qty": qty,
                    "total": total,
                    "client": str(request.get("client", "local-client")),
                }
                self._orders.append(order)
                return {
                    "ok": True,
                    "action": "submit_order",
                    "request_id": req_num,
                    "order": order,
                    "stored_orders": len(self._orders),
                }

            if action == "list_orders":
                return {
                    "ok": True,
                    "action": "list_orders",
                    "request_id": req_num,
                    "stored_orders": len(self._orders),
                    "orders": list(self._orders[-5:]),
                }

            raise ValueError(f"Unknown action: {action!r}")

    def snapshot(self):
        with self._lock:
            return self._requests, len(self._orders)


class OrderNodeApp:
    """Presentation layer plus local TCP server/client controls."""

    def __init__(self, root):
        self.root = root
        self.root.title("Chapter 6 | Distributed Order Service Node")
        self.root.geometry("1120x760")
        self.root.minsize(940, 680)
        self.root.configure(bg=BG_COLOR)

        self.logic = OrderServiceLogic()
        self.ui_queue = Queue()
        self.server_sock = None
        self.stop_event = threading.Event()
        self.active_endpoint = None

        self._build_ui()
        self._poll_queue()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=HEADER_BG, padx=24, pady=16)
        header.pack(fill="x")
        tk.Label(
            header,
            text="DISTRIBUTED ORDER SERVICE NODE",
            font=("Segoe UI", 19, "bold"),
            fg="#ffffff",
            bg=HEADER_BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Chapter 6 - Multi-tier TCP client-server console with concurrent JSON requests",
            font=("Segoe UI", 10),
            fg="#cbd5e1",
            bg=HEADER_BG,
        ).pack(anchor="w", pady=(3, 0))

        body = tk.Frame(self.root, bg=BG_COLOR, padx=20, pady=14)
        body.pack(fill="both", expand=True)

        controls = tk.Frame(body, bg=CARD_BG, padx=16, pady=12)
        controls.pack(fill="x")

        tk.Label(
            controls, text="Host", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=0, column=0, sticky="w")
        self.host_var = tk.StringVar(value=DEFAULT_HOST)
        ttk.Entry(controls, textvariable=self.host_var, width=15).grid(
            row=1, column=0, padx=(0, 10), pady=2, sticky="w"
        )

        tk.Label(
            controls, text="Port", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=0, column=1, sticky="w")
        self.port_var = tk.StringVar(value=str(DEFAULT_PORT))
        ttk.Entry(controls, textvariable=self.port_var, width=8).grid(
            row=1, column=1, padx=(0, 14), pady=2, sticky="w"
        )

        self.start_btn = tk.Button(
            controls,
            text="Start Server",
            command=self.start_server,
            bg=ACCENT_TEAL,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
        )
        self.start_btn.grid(row=1, column=2, padx=(0, 8))

        self.stop_btn = tk.Button(
            controls,
            text="Stop Server",
            command=self.stop_server,
            bg=ACCENT_RED,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
            state="disabled",
        )
        self.stop_btn.grid(row=1, column=3, padx=(0, 18))

        tk.Label(
            controls, text="Client Action", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=2, column=0, sticky="w", pady=(10, 0))
        self.action_var = tk.StringVar(value="submit_order")
        ttk.Combobox(
            controls,
            textvariable=self.action_var,
            values=("ping", "quote", "submit_order", "list_orders"),
            state="readonly",
            width=14,
        ).grid(row=3, column=0, padx=(0, 10), pady=2, sticky="w")

        tk.Label(
            controls, text="Item", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=2, column=1, sticky="w", pady=(10, 0))
        self.item_var = tk.StringVar(value="Mechanical Keyboard")
        ttk.Entry(controls, textvariable=self.item_var, width=22).grid(
            row=3, column=1, padx=(0, 10), pady=2, sticky="w"
        )

        tk.Label(
            controls, text="Qty", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=2, column=2, sticky="w", pady=(10, 0))
        self.qty_var = tk.StringVar(value="2")
        ttk.Entry(controls, textvariable=self.qty_var, width=7).grid(
            row=3, column=2, padx=(0, 10), pady=2, sticky="w"
        )

        tk.Label(
            controls, text="Unit Price", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).grid(row=2, column=3, sticky="w", pady=(10, 0))
        self.price_var = tk.StringVar(value="45.00")
        ttk.Entry(controls, textvariable=self.price_var, width=10).grid(
            row=3, column=3, padx=(0, 14), pady=2, sticky="w"
        )

        tk.Button(
            controls,
            text="Send Request",
            command=self.send_single_request,
            bg=ACCENT_BLUE,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
        ).grid(row=3, column=4, padx=(0, 8))

        tk.Button(
            controls,
            text="Burst (3 Clients)",
            command=self.send_burst_requests,
            bg=ACCENT_AMBER,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
        ).grid(row=3, column=5)

        status_row = tk.Frame(body, bg=BG_COLOR)
        status_row.pack(fill="x", pady=8)

        self.status_label = tk.Label(
            status_row,
            text="Server stopped",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10, "bold"),
        )
        self.status_label.pack(side="left")

        self.metrics_label = tk.Label(
            status_row,
            text="Requests: 0 | Orders Stored: 0",
            bg=BG_COLOR,
            fg=TEXT_DARK,
            font=("Segoe UI", 10),
        )
        self.metrics_label.pack(side="right")

        mid = tk.Frame(body, bg=BG_COLOR)
        mid.pack(fill="both", expand=True)

        left = tk.Frame(mid, bg=CARD_BG, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        tk.Label(
            left,
            text="Socket Activity & JSON Messages",
            font=("Segoe UI", 11, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w", pady=(0, 6))

        log_wrap = tk.Frame(left, bg=CARD_BG)
        log_wrap.pack(fill="both", expand=True)

        self.log_text = tk.Text(
            log_wrap,
            wrap="word",
            font=("Consolas", 9),
            bg=LOG_BG,
            fg=TEXT_DARK,
            relief="flat",
        )
        scrollbar = ttk.Scrollbar(log_wrap, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        right = tk.Frame(mid, bg=CARD_BG, padx=14, pady=12, width=310)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        tk.Label(
            right,
            text="Distributed Concepts",
            font=("Segoe UI", 11, "bold"),
            bg=CARD_BG,
            fg=HEADER_BG,
        ).pack(anchor="w", pady=(0, 4))

        concepts = [
            ("Distributed System", "Independent nodes cooperate by passing messages over a network."),
            ("Client-Server", "Clients initiate requests; the server accepts and responds."),
            ("Multi-Tier Design", "Separates UI, business logic, and transport layers cleanly."),
            ("TCP/IP & Framing", "IP locates the host, port picks the service; newline frames JSON."),
            ("Socket API", "Uses bind, listen, accept, connect, sendall, recv, and close."),
            ("Celery / Pyro4", "Higher-level frameworks for task queues and remote calls."),
        ]
        for title, desc in concepts:
            tk.Label(
                right,
                text=title,
                font=("Segoe UI", 9, "bold"),
                bg=CARD_BG,
                fg=ACCENT_TEAL,
            ).pack(anchor="w", pady=(6, 0))
            tk.Label(
                right,
                text=desc,
                wraplength=278,
                justify="left",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=TEXT_MUTED,
            ).pack(anchor="w")

        tk.Label(
            body,
            text="Loopback only (127.0.0.1 / localhost). Designed for local PDC demonstrations.",
            bg=BG_COLOR,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(8, 0))

    def _enqueue_log(self, text):
        timestamp = time.strftime("%H:%M:%S")
        self.ui_queue.put(("log", f"[{timestamp}] {text}"))

    def start_server(self):
        if self.server_sock is not None:
            return

        host = self.host_var.get().strip()
        if host not in ("127.0.0.1", "localhost"):
            messagebox.showerror("Safety limit", "Use 127.0.0.1 or localhost only.")
            return

        try:
            port = int(self.port_var.get().strip())
        except ValueError:
            messagebox.showerror("Invalid port", "Enter a numeric port.")
            return

        if not 1024 <= port <= 65535:
            messagebox.showerror("Invalid port", "Choose a port between 1024 and 65535.")
            return

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((host, port))
            sock.listen(8)
            sock.settimeout(0.4)
        except OSError as exc:
            messagebox.showerror("Server error", str(exc))
            return

        self.server_sock = sock
        self.active_endpoint = (host, port)
        self.stop_event.clear()

        self.status_label.config(text=f"Listening on {host}:{port}", fg=ACCENT_TEAL)
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self._enqueue_log(f"SERVER started on {host}:{port}")

        threading.Thread(
            target=self._accept_loop, args=(sock,), daemon=True
        ).start()

    def stop_server(self):
        if self.server_sock is None:
            return

        self.stop_event.set()
        sock = self.server_sock
        self.server_sock = None
        self.active_endpoint = None
        try:
            sock.close()
        except OSError:
            pass

        self.status_label.config(text="Server stopped", fg=TEXT_MUTED)
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self._enqueue_log("SERVER stopped")

    def _accept_loop(self, sock):
        while not self.stop_event.is_set():
            try:
                conn, addr = sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(
                target=self._handle_client, args=(conn, addr), daemon=True
            ).start()

    def _handle_client(self, conn, addr):
        with conn:
            conn.settimeout(3.0)
            try:
                request = recv_json_line(conn)
                self._enqueue_log(f"SERVER recv from {addr[0]}:{addr[1]} -> {request}")
                response = self.logic.process(request)
                send_json_line(conn, response)
                self._enqueue_log(f"SERVER sent to {addr[0]}:{addr[1]} -> {response}")
                self.ui_queue.put(("stats", self.logic.snapshot()))
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                err_payload = {"ok": False, "error": str(exc)}
                try:
                    send_json_line(conn, err_payload)
                except OSError:
                    pass
                self._enqueue_log(f"SERVER validation error ({addr[1]}): {exc}")
            except OSError as exc:
                self._enqueue_log(f"SERVER socket error ({addr[1]}): {exc}")

    def _run_client_call(self, host, port, payload, client_name):
        try:
            with socket.create_connection((host, port), timeout=3.0) as client_sock:
                client_sock.settimeout(3.0)
                send_json_line(client_sock, payload)
                reply = recv_json_line(client_sock)
                self._enqueue_log(f"CLIENT [{client_name}] reply -> {reply}")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._enqueue_log(f"CLIENT [{client_name}] error -> {exc}")

    def send_single_request(self):
        if self.active_endpoint is None:
            messagebox.showinfo("Server offline", "Click Start Server first.")
            return

        action = self.action_var.get()
        payload = {"action": action, "client": "ui-single"}

        if action in ("quote", "submit_order"):
            item = self.item_var.get().strip() or "Unnamed item"
            try:
                qty = int(self.qty_var.get().strip())
                price = float(self.price_var.get().strip())
            except ValueError:
                messagebox.showerror("Invalid values", "Enter a whole Qty and numeric Unit Price.")
                return
            if qty < 1 or price < 0:
                messagebox.showerror("Invalid values", "Qty must be >= 1 and Unit Price >= 0.")
                return
            payload.update({"item": item, "qty": qty, "unit_price": price})

        host, port = self.active_endpoint
        threading.Thread(
            target=self._run_client_call,
            args=(host, port, payload, action),
            daemon=True,
        ).start()

    def send_burst_requests(self):
        if self.active_endpoint is None:
            messagebox.showinfo("Server offline", "Click Start Server first.")
            return

        host, port = self.active_endpoint
        jobs = [
            ("burst-1", {"action": "ping", "client": "burst-1"}),
            (
                "burst-2",
                {
                    "action": "quote",
                    "item": "USB-C Hub",
                    "qty": 3,
                    "unit_price": 19.50,
                    "client": "burst-2",
                },
            ),
            (
                "burst-3",
                {
                    "action": "submit_order",
                    "item": "Wireless Mouse",
                    "qty": 1,
                    "unit_price": 29.00,
                    "client": "burst-3",
                },
            ),
        ]
        self._enqueue_log("BURST launching 3 concurrent TCP clients...")
        for name, payload in jobs:
            threading.Thread(
                target=self._run_client_call,
                args=(host, port, payload, name),
                daemon=True,
            ).start()

    def _poll_queue(self):
        while True:
            try:
                kind, data = self.ui_queue.get_nowait()
            except Empty:
                break

            if kind == "log":
                self.log_text.insert("end", data + "\n")
                self.log_text.see("end")
            elif kind == "stats":
                req_count, order_count = data
                self.metrics_label.config(
                    text=f"Requests: {req_count} | Orders Stored: {order_count}"
                )

        self.root.after(50, self._poll_queue)

    def close(self):
        self.stop_server()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = OrderNodeApp(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
