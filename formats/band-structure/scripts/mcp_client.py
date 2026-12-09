"""Minimal stdio JSON-RPC client for origin-mcp (line-delimited, one request at a time).

Environment overrides:
  ORIGIN_MCP_PY      python that has originpro installed
  ORIGIN_MCP_SERVER  path to origin_mcp_server.py
"""
import json
import os
import subprocess
import threading

DEFAULT_PY = os.path.expandvars(r"%LOCALAPPDATA%\..\dsh_origin_plugin\.venv\Scripts\python.exe")
DEFAULT_SERVER = "origin_mcp_server.py"


class MCP:
    def __init__(self, cmd=None, timeout=300):
        py = os.environ.get("ORIGIN_MCP_PY", DEFAULT_PY)
        server = os.environ.get("ORIGIN_MCP_SERVER", DEFAULT_SERVER)
        cmd = cmd or [py, server]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True,
                                  encoding="utf-8", bufsize=1)
        self.timeout = timeout
        self._id = 0
        self._init()

    def _send(self, obj):
        self.p.stdin.write(json.dumps(obj) + "\n")
        self.p.stdin.flush()

    def _recv(self):
        box = {}

        def read():
            box["line"] = self.p.stdout.readline()

        t = threading.Thread(target=read, daemon=True)
        t.start()
        t.join(self.timeout)
        if "line" not in box:
            raise TimeoutError("origin-mcp did not answer in %ss" % self.timeout)
        return box["line"]

    def _rpc(self, method, params=None):
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}})
        while True:
            line = self._recv()
            if not line:
                raise RuntimeError("origin-mcp closed the pipe")
            msg = json.loads(line)
            if msg.get("id") == self._id:
                return msg

    def _init(self):
        self._rpc("initialize", {"protocolVersion": "2024-11-05",
                                 "capabilities": {},
                                 "clientInfo": {"name": "band-structure", "version": "1.0"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

    def call(self, tool, args):
        msg = self._rpc("tools/call", {"name": tool, "arguments": args})
        res = msg.get("result", {})
        if "content" in res:
            parts = [c.get("text", "") for c in res["content"] if c.get("type") == "text"]
            return "\n".join(parts)
        return json.dumps(res, ensure_ascii=False)

    def close(self):
        try:
            self.p.terminate()
        except Exception:
            pass
