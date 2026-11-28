"""Tests for DEB metadata handling and bundled resource lookup."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pathlibex  # noqa: E402
from deb_metadata_parser import DebMetadataParser  # noqa: E402
from checksumex import verify_checksum  # noqa: E402
from deb_repository_client import DebRepositoryClient  # noqa: E402
from deb_service import DebService  # noqa: E402
from package_service import PackageService  # noqa: E402


def test_parse_depends_groups_strips_versions_and_arch():
    groups = DebMetadataParser.parse_depends_groups(
        "libc6 (>= 2.1), foo:any | bar [amd64], baz")
    assert groups == [["libc6"], ["foo", "bar"], ["baz"]]


def test_parse_provides():
    assert DebMetadataParser.parse_provides("mta, awk (= 1)") == ["mta", "awk"]


def test_resolve_uses_alternatives_and_provides():
    packages = {
        "app": {"depends": [["missing", "libb"], ["mail-transport-agent"]]},
        "libb": {"depends": []},
        "postfix": {"depends": [], "provides": ["mail-transport-agent"]},
    }
    required = DebService()._resolve_dependencies(["app"], packages)
    assert required == {"app", "libb", "postfix"}


def test_get_app_dir_points_to_bundled_resources():
    assert (pathlibex.get_app_dir() / "locales" / "en.json").exists()


def test_verify_checksum():
    digest = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    assert verify_checksum(b"hello", "sha256", digest)
    assert not verify_checksum(b"hello", "sha256", "0" * 64)


def test_download_verification_removes_bad_file(tmp_path):
    target = tmp_path / "pkg.deb"
    target.write_bytes(b"hello")
    PackageService._verify_download(str(target), ("sha256", "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"))
    try:
        PackageService._verify_download(str(target), ("sha256", "0" * 64))
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected RuntimeError")
    assert not target.exists()


def test_release_mismatch_raises():
    import hashlib

    class Resp:
        ok = True
        text = "SHA256:\n {} 5 main/binary-amd64/Packages.gz\n".format(
            "0" * 64)

    class Http:
        def get(self, url):
            return Resp()

    client = DebRepositoryClient(http_client=Http())
    url = "http://h/debian/dists/stable/main/binary-amd64/"
    try:
        client._verify_with_release(url, b"hello")
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected RuntimeError")
    Resp.text = "SHA256:\n {} 5 main/binary-amd64/Packages.gz\n".format(
        hashlib.sha256(b"hello").hexdigest())
    client._verify_with_release(url, b"hello")
