"""Runs inside FontForge's own Python: reads JSON requests on stdin, answers on stdout."""
import io
import json
import os
import pickle
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))


class _PlainUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"blocked {module}.{name} in font file")


# FontForge unpickles data stored in .sfd files on open, so a crafted font could run code.
pickle.loads = lambda data, **kw: _PlainUnpickler(
    io.BytesIO(data if isinstance(data, bytes) else data.encode("latin-1")), **kw
).load()

import tools  # noqa: E402  (needs the path and the pickle guard above)


def main():
    # FontForge's C code prints to stdout/stderr; send that to a log and keep the real stdout for replies.
    replies = os.fdopen(os.dup(1), "wb")
    log = tempfile.TemporaryFile()
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    for line in sys.stdin.buffer:
        request = json.loads(line)
        log.seek(0)
        log.truncate()
        try:
            reply = {"result": tools.to_json(tools.TOOLS[request["tool"]](**request["args"]))}
        except (Exception, SystemExit) as e:
            in_script = request["tool"] == "run_python"
            reply = {"error": traceback.format_exc() if in_script else f"{type(e).__name__}: {e}"}
        sys.stdout.flush()
        sys.stderr.flush()
        log.seek(0)
        reply["log"] = log.read().decode("utf-8", "replace").strip()
        replies.write(json.dumps(reply).encode() + b"\n")
        replies.flush()


main()
