"""Small MCP stdio client that keeps the raw bytes of every reply."""
import json, os, queue, subprocess, threading


class Server:
    def __init__(self, cmd, env=None):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env={**os.environ, **(env or {})})
        self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.n = 0
        self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "study", "version": "1"}}, 60)
        self._send(b'{"jsonrpc":"2.0","method":"notifications/initialized"}')

    def _read(self):
        for line in self.p.stdout:
            self.q.put(line)

    def _send(self, raw):
        self.p.stdin.write(raw + b"\n")
        self.p.stdin.flush()

    def call(self, method, params, timeout=30, raw_params=None):
        """raw_params lets a caller send exact JSON text for the arguments."""
        self.n += 1
        body = raw_params if raw_params is not None else json.dumps(params)
        self._send(f'{{"jsonrpc":"2.0","id":{self.n},"method":"{method}","params":{body}}}'.encode())
        while True:
            line = self.q.get(timeout=timeout)
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == self.n:
                return line, msg

    def close(self):
        self.p.kill()
