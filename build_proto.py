#!/usr/bin/env python3
"""Generate gRPC stubs from image_lifter.proto."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
PROTO_DIR = ROOT / "infrastructure" / "grpc"

subprocess.run(
    [
        sys.executable, "-m", "grpc_tools.protoc",
        f"--proto_path={PROTO_DIR}",
        f"--python_out={PROTO_DIR}",
        f"--grpc_python_out={PROTO_DIR}",
        str(PROTO_DIR / "image_lifter.proto"),
    ],
    check=True,
)
print("Proto stubs generated in", PROTO_DIR)
