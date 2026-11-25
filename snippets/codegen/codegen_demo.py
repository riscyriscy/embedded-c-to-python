"""Generate frame_gen.h from frame.toml, build the C check program and compare it with the
frametool package. Run: python3 codegen_demo.py   (needs: gcc)"""

import random
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "frametool-py" / "src"))
from frametool.protocol import Frame, MessageType, Telemetry, TelemetryStatus

TOML = HERE / "frame.toml"


def sh(*cmd: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, input=stdin, check=False, capture_output=True, text=True)


def gen(source: Path, header: Path, *flags: str) -> str:
    done = sh(sys.executable, str(HERE / "gen_c.py"), str(source), str(header), *flags)
    return f"{done.stdout.strip() or 'written'} (status {done.returncode})"


def make_case(rng: random.Random) -> tuple[int, int, bytes]:
    payload = rng.randbytes(rng.randint(0, 32))
    return rng.choice(list(MessageType)), rng.randrange(256), payload


def main() -> None:
    text = TOML.read_text(encoding="utf-8")
    defn = tomllib.loads(text)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        header, exe = tmp / "frame_gen.h", tmp / "frame_check"
        edited = tmp / "edited.toml"
        print("generate:", gen(TOML, header))
        print("check:", gen(TOML, header, "--check"))
        edited.write_text(text.replace("PONG = 0x02", "PONG = 0x03"), encoding="utf-8")
        print("check after PONG = 0x03:", gen(edited, header, "--check"))
        flags = ("-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(tmp))
        cc = sh("gcc", *flags, "-o", str(exe), str(HERE / "frame_check.c"))
        print("gcc status", cc.returncode)
        rng = random.Random(1)
        cases = [make_case(rng) for _ in range(200)]
        feed = "".join(f"{t:x} {s} {p.hex() or '-'}\n" for t, s, p in cases)
        sizes, *frames = sh(str(exe), stdin=feed).stdout.splitlines()
        print(sizes)
        same = sum(f == Frame(*c).to_bytes().hex() for f, c in zip(frames, cases))
        print(f"{same} of {len(cases)} frames identical to frametool.Frame.to_bytes()")
        agree = sizes.endswith(f"telemetry {Telemetry.WIRE.size}")
        print("telemetry size agrees:", agree)
    print("types agree:", defn["types"] == {m.name: m.value for m in MessageType})
    flags_py = {m.name: m.value for m in TelemetryStatus if m.value}
    print("status flags agree:", defn["status"] == flags_py)


if __name__ == "__main__":
    main()
