from pathlib import Path
import sys

# Make the src/ package importable when running this script from the project root.
sys.path.insert(0, str(Path(__file__).parent / "src"))

from reconciliation.cli import main

if __name__ == "__main__":
    main()
