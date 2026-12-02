"""Server-Sent Events (SSE) hub for real-time status broadcasting."""
import json
import threading
from datetime import datetime
from queue import Empty, Full, Queue


class StatusHub:
    """Fan-out queue that broadcasts router status updates to SSE clients."""

    def __init__(self, maxsize: int = 2000):
        self._queue: Queue = Queue(maxsize=maxsize)
        self._subscribers: list[Queue] = []
        self._lock = threading.Lock()

    # ── producers ────────────────────────────────────────────────
    @property
    def queue(self) -> Queue:
        """Raw queue handed to the scheduler backend."""
        return self._queue

    def emit(self, router_id, status, message=''):
        try:
            self._queue.put_nowait({
                'router_id': router_id,
                'status': status,
                'message': message,
                'timestamp': datetime.utcnow().isoformat(),
            })
        except Full:
            pass

    # ── consumers ────────────────────────────────────────────────
    def subscribe(self, maxsize: int = 200) -> Queue:
        q: Queue = Queue(maxsize=maxsize)
        with self._lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: Queue) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)

    def _broadcast(self, msg) -> None:
        with self._lock:
            subscribers = list(self._subscribers)
        dead = []
        for q in subscribers:
            try:
                q.put_nowait(msg)
            except Full:
                dead.append(q)
        if dead:
            with self._lock:
                for q in dead:
                    if q in self._subscribers:
                        self._subscribers.remove(q)

    def _run(self) -> None:
        while True:
            try:
                msg = self._queue.get(timeout=1)
            except Empty:
                continue
            self._broadcast(msg)

    def start(self) -> 'StatusHub':
        threading.Thread(target=self._run, daemon=True).start()
        return self

    def stream(self):
        """Generator yielding SSE frames for one client connection."""
        q = self.subscribe()
        try:
            yield 'event: ping\ndata: {}\n\n'
            while True:
                try:
                    msg = q.get(timeout=15)
                    yield f'event: status\ndata: {json.dumps(msg)}\n\n'
                except Empty:
                    yield 'event: ping\ndata: {}\n\n'
        finally:
            self.unsubscribe(q)


# Module-level singleton shared by services and routes.
status_hub = StatusHub().start()