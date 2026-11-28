import gzip
import hashlib
import io
import logging

from http_client import HttpClient
from pathlibex import ensure_trailing_slash

logger = logging.getLogger(__name__)


class DebRepositoryClient:

    def __init__(self, http_client=None):
        self._http = http_client or HttpClient()

    def fetch_packages(self, repo_url):
        repo_url = ensure_trailing_slash(repo_url)
        packages_url = repo_url + "Packages.gz"
        response = self._http.get(packages_url)
        response.raise_for_status()
        self._verify_with_release(repo_url, response.content)
        with gzip.GzipFile(fileobj=io.BytesIO(response.content)) as handle:
            return handle.read().decode("utf-8", errors="replace")

    def _verify_with_release(self, repo_url: str, blob: bytes) -> None:
        """Verify Packages.gz against the suite Release SHA256 list.

        Verification is skipped when the Release file or entry is missing.
        """
        marker = "/dists/"
        index = repo_url.find(marker)
        if index == -1:
            return
        rest = repo_url[index + len(marker):]
        suite, _, relative = rest.partition("/")
        if not suite or not relative:
            return
        release_url = f"{repo_url[:index + len(marker)]}{suite}/Release"
        entry = relative + "Packages.gz"
        try:
            response = self._http.get(release_url)
            if not response.ok:
                return
            release = response.text
        except OSError:
            return

        in_sha256 = False
        for line in release.splitlines():
            if not line.startswith(" "):
                in_sha256 = line.strip() == "SHA256:"
                continue
            if not in_sha256:
                continue
            parts = line.split()
            if len(parts) == 3 and parts[2] == entry:
                actual = hashlib.sha256(blob).hexdigest()
                if actual.lower() != parts[0].lower():
                    raise RuntimeError(
                        f"Checksum mismatch for {repo_url}Packages.gz")
                return
        logger.warning("Release has no SHA256 entry for %s; not verified",
                       entry)
