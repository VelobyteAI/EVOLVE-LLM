import select
import socket
import sys
import time

PATIENCE = 10


def ask(path):
    host = socket.socket(socket.AF_UNIX)
    try:
        host.connect(path)
        socket.send_fds(host, [b"\0"], [0])
        return host if host.recv(1) else None
    except (BrokenPipeError, ConnectionResetError):
        return None


def main(path):
    until = time.monotonic() + PATIENCE
    try:
        while not (host := ask(path)):
            if time.monotonic() > until:
                raise SystemExit(f"the host at {path} serves another worker")
            time.sleep(0.05)
    except OSError as error:
        raise SystemExit(f"no host at {path}: {error.strerror}")
    said = b"".join(iter(lambda: host.recv(4096), b""))
    if said:
        raise SystemExit(f"the host at {path} refuses: {said.decode()}")
    if not any(events & select.POLLHUP for _, events in poll(0)):
        raise SystemExit(f"the host at {path} ended")


def poll(end):
    watch = select.poll()
    watch.register(end, select.POLLIN)
    return watch.poll(0)


if __name__ == "__main__":
    main(*sys.argv[1:])
