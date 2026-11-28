#!python3
"""Checksum helpers."""
import hashlib


def verify_checksum(data: bytes, algorithm: str, expected: str) -> bool:
    """Return True if the digest of data matches the expected hex digest."""
    try:
        digest = hashlib.new(algorithm.lower().replace("-", ""))
    except ValueError:
        return False
    digest.update(data)
    return digest.hexdigest().lower() == expected.strip().lower()


def file_digest(path: str, algorithm: str) -> str:
    """Compute the hex digest of a file."""
    digest = hashlib.new(algorithm.lower().replace("-", ""))
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
