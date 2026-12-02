import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from umlkit import write_all
from diagrams_a import ALL_A
try:
    from diagrams_b import ALL_B
except ImportError:
    ALL_B = []
diagrams = [f() for f in ALL_A + ALL_B]
write_all(diagrams, Path(__file__).parent.parent / "uml", "GIKI-Nexus-UML-all.drawio")
print(len(diagrams), "diagrams")
