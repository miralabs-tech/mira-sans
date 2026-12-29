"""Holds two folders of raw fonts to the byte, dates aside: python compare/same.py <folder> <folder>. Exit 1 when one differs."""
import os
import struct
import sys


def undated(path):
    data = bytearray(open(path, "rb").read())
    for i in range(struct.unpack(">H", data[4:6])[0]):
        at = 12 + 16 * i
        if data[at:at + 4] == b"head":
            head = struct.unpack(">I", data[at + 8:at + 12])[0]
            data[at + 4:at + 8] = data[head + 8:head + 12] = bytes(4)
            data[head + 20:head + 36] = bytes(16)
    return bytes(data)


one, two = sys.argv[1:]
names = sorted(os.listdir(one))
bad = [n for n in names if not os.path.exists(os.path.join(two, n)) or undated(os.path.join(one, n)) != undated(os.path.join(two, n))]
print(f"{len(names)} fonts, {len(bad)} different", *bad)
sys.exit(bool(bad) or not names)
