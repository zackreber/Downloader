#!/usr/bin/env python3
"""Проверка BOM во всех Python файлах."""


def check_file(path):
    with open(path, "rb") as f:
        data = f.read(10)
        has_bom = data[:3] == b"\xef\xbb\xbf"
        print(f"{path}: BOM={has_bom}")
        return has_bom


if __name__ == "__main__":
    import glob

    for path in glob.glob("*.py"):
        check_file(path)
