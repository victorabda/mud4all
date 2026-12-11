import asyncio
import warnings

from mud4all.netthread import NetThread


def test_stop_runs_final_and_cancels_pending_without_warnings():
    done = []

    async def forever():
        try:
            await asyncio.sleep(3600)
        finally:
            done.append("cancelado")

    async def final():
        await asyncio.sleep(0.01)
        done.append("final")

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        net = NetThread()
        net.submit(forever())
        net.stop(final())
    assert done == ["final", "cancelado"]
    assert net.loop.is_closed()
