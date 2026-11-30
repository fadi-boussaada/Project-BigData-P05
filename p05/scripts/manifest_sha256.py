#!/usr/bin/env python3
"""Print the SHA-256 digest of one manifest file without displaying its contents."""
import hashlib
import sys

digest = hashlib.sha256()
with open(sys.argv[1], "rb") as source:
    for block in iter(lambda: source.read(1024 * 1024), b""):
        digest.update(block)
print(digest.hexdigest())
