"""Keep ordinary test runs offline even when a private live provider is configured."""

import socket

import pytest


@pytest.fixture(autouse=True)
def block_external_test_connections(monkeypatch):
    original_connect = socket.socket.connect

    def local_connections_only(connection, address):
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1", "localhost"}:
            return original_connect(connection, address)
        raise AssertionError("External network connections are disabled during pytest")

    monkeypatch.setattr(socket.socket, "connect", local_connections_only)
