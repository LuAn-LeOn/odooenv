import socket

import pytest

from odooenv.core.ports import find_free_port, is_port_available


def test_invalid_port_raises() -> None:
    with pytest.raises(ValueError):
        is_port_available(0)


def test_find_free_port_skips_bound_port() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        occupied = sock.getsockname()[1]

        free_port = find_free_port(occupied)

        assert free_port != occupied
        assert free_port > occupied
