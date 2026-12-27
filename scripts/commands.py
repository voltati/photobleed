"""Run one small headless edit and PNG render for every registered command."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys


EXPECTED_COUNT = 103
POINT = {"x": 7, "y": 4}
RECT = {"x": 2, "y": 3, "width": 12, "height": 11}
PARAMS = {
    "document.pixel": POINT,
    "document.sampleColor": POINT,
    "paint.bucket": POINT,
    "select.magicWand": POINT,
    "select.rect": RECT,
    "select.lasso": {"points": [[2, 1], [9, 9], [8, 15], [2, 11]]},
    "paint.stroke": {"points": [[5, 3], [16, 8]]},
    "paint.gradient": {"from": [2, 1], "to": [14, 9]},
    "shape.create": {"rect": [1, 1, 16, 12]},
    "image.imageSize": {"percent": 50},
    "image.canvasSize": {"width": 25},
    "image.crop": RECT,
    "layer.setProps": {"opacity": 0.65, "name": "Brighter"},
    "layer.select": {"name": "Background"},
    "layer.translate": {"dx": 3, "dy": 1},
    "edit.transform": {"rotate": 30},
    "edit.fill": {"color": "#da72ee"},
    "layer.arrange.bringToFront": {"layer": "First"},
    "layer.arrange.bringForward": {"layer": "First"},
}


def command(name, params=None):
    if params is None:
        params = PARAMS.get(name, {})
    return {"command": name, "params": params}


def prepare(name):
    steps = [command("layer.new.layer", {"name": "First"}), command("paint.gradient")]
    prerequisite = {
        "edit.redo": "edit.undo",
        "edit.paste": "edit.copy",
        "layer.ungroupLayers": "layer.groupLayers",
        "layer.layerMask.apply": "layer.layerMask.revealAll",
        "layer.layerMask.enabled": "layer.layerMask.revealAll",
        "layer.layerMask.delete": "layer.layerMask.revealAll",
    }
    if name.startswith("layer.arrange."):
        steps.append(command("layer.new.layer", {"name": "Second"}))
    if name in prerequisite:
        steps.append(command(prerequisite[name]))
    if (name.startswith("select.modify.") or name.endswith("Selection")
            or name in {"select.inverse", "select.deselect"}):
        steps.append(command("select.rect"))
    steps.append(command(name))
    return steps


def requests(names):
    for name in names:
        yield {"id": name, "method": "doc.new", "params": {"width": 23, "height": 19}}
        yield {"id": name, "method": "batch", "params": {"steps": prepare(name)}}
        yield {"id": name, "method": "doc.render"}
        yield {"id": name, "method": "doc.close"}


def check(request, reply):
    assert reply["id"] == request["id"] and reply["ok"], reply
    result = reply["result"]
    if request["method"] == "batch":
        assert result["failed"] == 0, result
        assert result["completed"] == len(request["params"]["steps"]), result
    elif request["method"] == "doc.render":
        assert result["mime"] == "image/png"
        data = base64.b64decode(result["base64"], validate=True)
        assert data.startswith(b"\x89PNG\r\n\x1a\n") and data[-8:-4] == b"IEND"


def framing(exe, env):
    # Force a request to span several 16 KiB reads, reject one line over
    # the 1 MiB limit, then accept the next request even without a final LF.
    frame = b'{"id":42,"method":"methods"}'
    stream = b" \r\n" + b" " * 65536 + frame + b"\n" + b"x" * 1048577 + b"\n" + frame
    result = subprocess.run([exe, "serve"], env=env, input=stream, timeout=15,
                            check=True, stdout=subprocess.PIPE)
    first, error, last = map(json.loads, result.stdout.splitlines())
    assert first["ok"] and first["id"] == 42 and first == last
    assert error["id"] is None and not error["ok"] and "1 MiB" in error["error"]


def main(exe):
    env = os.environ.copy()
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    framing(exe, env)
    specs = json.loads(subprocess.check_output([exe, "commands", "--json"], env=env))
    names = [spec["id"] for spec in specs]
    assert len(names) == len(set(names)) == EXPECTED_COUNT, names
    frames = list(requests(names))
    process = subprocess.run(
        [exe, "serve"], env=env, text=True, timeout=30, check=True,
        input="".join(json.dumps(frame) + "\n" for frame in frames),
        stdout=subprocess.PIPE,
    )
    lines = process.stdout.splitlines()
    assert len(lines) == len(frames), f"{len(lines)} replies for {len(frames)} requests"
    failures = set()
    for request, line in zip(frames, lines):
        try:
            check(request, json.loads(line))
        except (AssertionError, KeyError, ValueError) as error:
            failures.add(request["id"])
            print(request["id"], request["method"], str(error)[-300:], file=sys.stderr)
    print(f"{len(names) - len(failures)}/{len(names)} commands and renders passed, {len(lines)} replies")
    return int(bool(failures))


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[1] / "build" / "photobleed"
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else default))
