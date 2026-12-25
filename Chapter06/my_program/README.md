# Chapter 6: Distributed Order Service Node

A local multi-tier client-server application built with Python TCP sockets (`127.0.0.1:6060` by default). It accepts concurrent JSON requests from clients, applies order pricing logic, and records orders in a thread-safe in-memory store.

## Architecture (Multi-Tier Separation)

- **Transport layer:** Newline-delimited JSON over TCP using Python's `socket` API (`socket()`, `bind()`, `listen()`, `accept()`, `connect()`, `sendall()`, `recv()`, `close()`).
- **Business logic layer (`OrderServiceLogic`):** Processes `ping`, `quote`, `submit_order`, and `list_orders` actions with `threading.Lock` protecting shared state.
- **Presentation layer (`OrderNodeApp`):** Tkinter console for starting/stopping the server, sending single requests or a 3-client concurrent burst, and viewing live request/response logs.

## Lecture Concepts Covered

- **Parallel vs. distributed computing:** One tightly coupled machine versus independent processes exchanging messages over a network.
- **Benefits and trade-offs:** Shared state, concurrent client access, and service separation versus network latency, framing, and error handling.
- **TCP/IP addressing:** Host IP (`127.0.0.1`) identifies the machine; port (`1024-65535`) identifies the service endpoint.
- **Distributed frameworks:** Relates raw socket services to higher-level tools such as Celery (distributed task queues) and Pyro4 (remote method invocation).

## Requirement

Uses Python standard-library modules only (`socket`, `threading`, `json`, `queue`, `tkinter`). No extra packages required.

## Run

Run `python main.py` (or `py main.py`) from this directory, click **Start Server**, then try **Send Request** or **Burst (3 Clients)**.

Note: Bound strictly to loopback (`127.0.0.1` / `localhost`) for local learning, not external network deployment.
