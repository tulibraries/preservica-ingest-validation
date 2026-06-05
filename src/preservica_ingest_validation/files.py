import hashlib
from pathlib import Path


FIXITY_ALGORITHMS = {
    "MD5": "md5",
    "SHA-256": "sha256",
}


def file_fixities(path, chunk_size=1024 * 1024):
    path = Path(path)

    digests = {
        label: hashlib.new(algorithm)
        for label, algorithm in FIXITY_ALGORITHMS.items()
    }

    with path.open("rb") as file_object:
        for chunk in iter(lambda: file_object.read(chunk_size), b""):
            for digest in digests.values():
                digest.update(chunk)

    return {
        label: digest.hexdigest()
        for label, digest in digests.items()
    }