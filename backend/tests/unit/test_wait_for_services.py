import argparse

import pytest

from scripts import wait_for_services as w


def test_parse_target_accepts_host_port_and_rejects_bad_input():
    assert w.parse_target("postgres:5432") == ("postgres", 5432)
    for bad in ["postgres", ":5432", "postgres:", "postgres:abc", "postgres:0", "postgres:70000"]:
        with pytest.raises(argparse.ArgumentTypeError):
            w.parse_target(bad)


def test_wait_returns_once_every_port_opens():
    opened = {("redis", 6379)}
    calls = []

    def check(host, port):
        calls.append(host)
        if len(calls) > 2:
            opened.add(("postgres", 5432))
        return (host, port) in opened

    now = [0.0]
    left = w.wait(
        [("postgres", 5432), ("redis", 6379)],
        timeout=10,
        check=check,
        clock=lambda: now[0],
        sleep=lambda s: now.__setitem__(0, now[0] + s),
    )
    assert left == []


def test_wait_reports_ports_still_closed_at_timeout():
    now = [0.0]
    left = w.wait(
        [("qdrant", 6333)],
        timeout=3,
        check=lambda h, p: False,
        clock=lambda: now[0],
        sleep=lambda s: now.__setitem__(0, now[0] + s),
    )
    assert left == [("qdrant", 6333)]


def test_main_exit_code(monkeypatch):
    monkeypatch.setattr(w, "wait", lambda targets, timeout: [])
    assert w.main(["postgres:5432"]) == 0
    monkeypatch.setattr(w, "wait", lambda targets, timeout: targets)
    assert w.main(["postgres:5432", "--timeout", "1"]) == 1
