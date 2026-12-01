import cProfile
import pstats
from contextlib import contextmanager


@contextmanager
def profiler(sort_by: tuple[str, ...] = ("tottime", "calls"), top_n: int = 2000):
    profiler = cProfile.Profile()
    try:
        profiler.enable()
        yield profiler
    finally:
        profiler.disable()
        stats = pstats.Stats(profiler).sort_stats(*sort_by)
        stats.print_stats(top_n)
