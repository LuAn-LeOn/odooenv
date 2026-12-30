import json
import subprocess

import pytest

from odooenv.core.environment import build_environment_plan
from odooenv.core.ports import DockerPortReservation, find_free_port, get_docker_port_reservations


def completed(argv, stdout="", stderr="", code=0):
    return subprocess.CompletedProcess(argv, code, stdout, stderr)


def test_reads_stopped_and_running_container_bindings(monkeypatch):
    data = [
        {"Name": "/stopped-odoo", "State": {"Status": "exited"},
         "HostConfig": {"PortBindings": {"8069/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8069"}],
                                          "9999/udp": [{"HostPort": "9999"}]}}},
        {"Name": "/db", "State": {"Status": "running"},
         "HostConfig": {"PortBindings": {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": "5432"}]}}},
        {"Name": "/dynamic", "State": {"Status": "created"},
         "HostConfig": {"PortBindings": {"8069/tcp": [{"HostPort": ""}]}}},
    ]
    def fake_run(command, **kwargs):
        if command[:3] == ["docker", "ps", "-aq"]:
            return completed(command, "one\ntwo\nthree\n")
        if command[:2] == ["docker", "inspect"]:
            return completed(command, json.dumps(data))
        raise AssertionError(command)
    monkeypatch.setattr("odooenv.core.ports.subprocess.run", fake_run)
    found = get_docker_port_reservations()
    assert [(r.port, r.container, r.status) for r in found] == [
        (5432, "db", "running"), (8069, "stopped-odoo", "exited")
    ]


def test_plan_skips_stopped_reserved_ports_and_does_not_duplicate(monkeypatch, tmp_path):
    monkeypatch.setattr("odooenv.core.ports.is_port_available", lambda port, **kwargs: True)
    # find_free_port uses core.ports.is_port_available, so keep that original function.
    from odooenv.core import ports
    monkeypatch.setattr("odooenv.core.environment.find_free_port", ports.find_free_port)
    reserved = tuple(DockerPortReservation(port=p, container="old", status="exited",
                                           container_port="8069/tcp") for p in (8069, 8071, 8072, 5432))
    plan = build_environment_plan(name="test-new", odoo_version="20.0",
        postgres_exposed=True, workspace=tmp_path, docker_reservations=reserved)
    ports_assigned = {plan.http_port, plan.longpolling_port, plan.gevent_port, plan.postgres_port}
    assert len(ports_assigned) == 4
    assert ports_assigned.isdisjoint({8069, 8071, 8072, 5432})
    assert plan.http_port == 8070
    assert plan.longpolling_port == 8073
    assert plan.gevent_port == 8074
    assert plan.postgres_port == 5433


def test_docker_inspection_failure_is_not_silently_ignored(monkeypatch):
    monkeypatch.setattr("odooenv.core.ports.subprocess.run",
        lambda argv, **kwargs: completed(argv, stderr="permission denied", code=1))
    with pytest.raises(RuntimeError, match="permission denied"):
        get_docker_port_reservations()


def test_find_free_port_avoids_reservations(monkeypatch):
    monkeypatch.setattr("odooenv.core.ports.is_port_available", lambda port, **kwargs: True)
    assert find_free_port(8069, reserved_ports={8069, 8070}) == 8071
