"""Keep document work off the event loop and bound CPU-intensive requests."""
from threading import BoundedSemaphore
import anyio

_analysis = BoundedSemaphore(2)
_extraction = anyio.CapacityLimiter(2)


class BusyError(Exception):
    pass


def analyze_in_worker(analyze, text, sources):
    # FastAPI dispatches sync endpoints to its worker pool.
    if not _analysis.acquire(blocking=False):
        raise BusyError()
    try:
        return analyze(text, sources)
    finally:
        _analysis.release()


async def extract_in_worker(function, *args):
    return await anyio.to_thread.run_sync(function, *args, limiter=_extraction)
