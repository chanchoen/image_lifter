import sys
from pathlib import Path

# grpcio-tools generates stubs with bare `import image_lifter_pb2` (no package prefix).
# Adding this directory to sys.path lets those generated imports resolve correctly.
_HERE = Path(__file__).parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
