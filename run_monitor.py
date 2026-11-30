"""Start the local monitor on the preferred port or the next free port."""
from __future__ import annotations

import argparse
import socket

import uvicorn


def port_is_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return sock.connect_ex((host, port)) != 0


def choose_port(host: str, preferred: int, attempts: int = 20) -> int:
    for port in range(preferred, preferred + attempts):
        if port_is_free(host, port):
            return port
    raise RuntimeError(f"Nenhuma porta livre encontrada entre {preferred} e {preferred + attempts - 1}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inicia o monitor GEX BTC")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    port = choose_port(args.host, args.port)
    print(f"Monitor disponível em http://{args.host}:{port}/", flush=True)
    uvicorn.run("server:app", host=args.host, port=port, reload=False)


if __name__ == "__main__":
    main()
