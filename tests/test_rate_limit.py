from concurrent.futures import ThreadPoolExecutor

from apps.api.app.rate_limit import SlidingWindowLimiter


def test_sliding_window_boundary_and_expired_key_reclamation():
    clock = [0.0]
    limiter = SlidingWindowLimiter(max_keys=2, clock=lambda: clock[0])
    assert limiter.allow('old', 2)
    clock[0] = 10
    assert limiter.allow('old', 2)
    assert not limiter.allow('old', 2)
    assert limiter.allow('other', 2)
    clock[0] = 60
    assert limiter.allow('old', 2)  # The request at t=0 expired; t=10 remains.
    assert not limiter.allow('old', 2)
    assert not limiter.allow('new', 2)
    clock[0] = 70
    assert limiter.allow('new', 2)  # The idle "other" window was reclaimed.
    assert len(limiter._windows) == 2


def test_capacity_does_not_evict_or_reset_active_limits():
    clock = [0.0]
    limiter = SlidingWindowLimiter(max_keys=3, clock=lambda: clock[0])
    for key in ('a', 'b', 'c'):
        assert limiter.allow(key, 1)
    for index in range(1000):
        assert not limiter.allow(('new-path', index), 1)
    assert len(limiter._windows) == 3
    assert not limiter.allow('a', 1)
    clock[0] = 60
    assert limiter.allow('new-path', 1)
    assert len(limiter._windows) == 1


def test_parallel_calls_cannot_exceed_the_limit():
    limiter = SlidingWindowLimiter(clock=lambda: 0)
    with ThreadPoolExecutor(max_workers=16) as pool:
        allowed = list(pool.map(lambda _: limiter.allow('same', 6), range(80)))
    assert sum(allowed) == 6


def test_accounts_apps_and_clients_have_separate_windows():
    limiter = SlidingWindowLimiter(clock=lambda: 0)
    keys = [('route', 'a', 'shop', 'path'), ('route', 'b', 'shop', 'path'),
            ('route', 'a', 'wallet', 'path'), ('account', 'a', 'shop', 'path')]
    for key in keys:
        assert limiter.allow(key, 1)
        assert not limiter.allow(key, 1)
