"""Allow `python -m crown` as well as the `crown` console script."""

from crown.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
