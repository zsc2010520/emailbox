"""Drive the MCP handshake in protocol order; never close stdin before receiving tools."""
import json
import subprocess
import threading


def tools_for(command):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as process:
        timeout = threading.Timer(45, process.kill)
        timeout.start()
        try:
            def request(method, params, identifier=None):
                msg = dict(jsonrpc="2.0", method=method, params=params)
                if identifier is not None:
                    msg["id"] = identifier
                print(json.dumps(msg), file=process.stdin, flush=True)
                if identifier is None:
                    return
                for line in process.stdout:
                    response = json.loads(line)
                    if response.get("id") == identifier:
                        if "error" in response:
                            raise AssertionError(response["error"])
                        return response["result"]
                raise AssertionError("No MCP reply for " + method)
            request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": "test", "version": "1"}}, 1)
            request("notifications/initialized", {})
            tools = request("tools/list", {}, 2)["tools"]
            process.stdin.close()
            assert process.wait(timeout=15) == 0
            return {item["name"] for item in tools}
        finally:
            timeout.cancel()
            if process.poll() is None:
                process.kill()
