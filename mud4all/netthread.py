"""Threads de trabalho: o loop asyncio da rede e as filas de tarefas demoradas (sons, downloads)."""

from __future__ import annotations

import asyncio
import logging
import queue
import threading
from concurrent.futures import Future
from typing import Callable, Coroutine, Optional

log = logging.getLogger(__name__)


class Worker:
    """Faz uma tarefa por vez numa thread própria, criada só no primeiro pedido.

    Uma tarefa que falha é registrada no log e não para as seguintes.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self._queue: Optional[queue.Queue] = None
        self._lock = threading.Lock()

    def submit(self, job: Callable[[], None]) -> None:
        """Põe a tarefa na fila; a thread só é criada na primeira tarefa."""
        with self._lock:
            if self._queue is None:
                self._queue = queue.Queue()
                threading.Thread(target=self._work, args=(self._queue,), name=self.name, daemon=True).start()
        self._queue.put(job)

    def _work(self, jobs: queue.Queue) -> None:
        while True:
            job = jobs.get()
            try:
                job()
            except Exception:
                log.exception("Erro na thread %s", self.name)


class NetThread:
    """O loop asyncio da rede, rodando numa thread própria."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, name="mud4all-net", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def submit(self, coro: Coroutine) -> Future:
        """Roda a corrotina na thread da rede. Pode ser chamado de qualquer thread."""
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def call(self, fn, *args) -> None:
        """Chama a função na thread da rede, sem esperar. Pode ser chamado de qualquer thread."""
        self.loop.call_soon_threadsafe(fn, *args)

    def stop(self, final: Coroutine | None = None, timeout: float = 2.0) -> None:
        """Roda `final` (ex.: desconectar), cancela o que sobrou e para o loop sem avisos."""
        if not self._thread.is_alive():
            if final is not None:
                final.close()
            return

        async def shutdown() -> None:
            if final is not None:
                try:
                    await asyncio.wait_for(final, timeout)
                except Exception:
                    pass
            current = asyncio.current_task()
            pending = [t for t in asyncio.all_tasks() if t is not current]
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)

        try:
            asyncio.run_coroutine_threadsafe(shutdown(), self.loop).result(timeout + 1)
        except Exception:
            pass
        self.loop.call_soon_threadsafe(self.loop.stop)
        self._thread.join(timeout=2)
        if not self.loop.is_running():
            self.loop.close()
