"""Compatibility entry point for loading the sample quiz bank."""

from backend import sample_data as _sample_data

BANK = _sample_data.BANK
DB = _sample_data.DB


def main() -> None:
    _sample_data.DB = DB
    _sample_data.main()


if __name__ == "__main__":
    main()
