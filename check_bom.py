#!/usr/bin/env python3
"""Проверка BOM в файлах."""


def check_file(path):
    with open(path, "rb") as f:
        data = f.read(10)
        has_bom = data[:3] == b"\xef\xbb\xbf"
        print(f"File: {path}")
        print(f"  Has BOM: {has_bom}")
        if not has_bom:
            print(f"  First 20 bytes (hex): {data[:20].hex()}")
        return has_bom


if __name__ == "__main__":
    main_window = "A:\\development\\Downloader\\app\\ui\\main_window.py"
    check_file(main_window)
