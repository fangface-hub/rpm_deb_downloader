#!python3
"""Debian package metadata parser."""
import typing

from pathlibex import ensure_trailing_slash


class DebMetadataParser:
    """Debian package metadata parser."""

    @staticmethod
    def parse_control_paragraphs(
            text: str) -> typing.Generator[dict, None, None]:
        """Parse control paragraphs from Debian package metadata.

        Parameters
        ----------
        text : str
            The control file content.

        Returns
        ------
        dict
            A dictionary representing a control paragraph.
        """
        paragraph = {}
        current_key = None

        for line in text.splitlines():
            if not line.strip():
                if paragraph:
                    yield paragraph
                    paragraph = {}
                    current_key = None
                continue

            if line[0].isspace() and current_key:
                paragraph[current_key] += " " + line.strip()
                continue

            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            current_key = key.strip()
            paragraph[current_key] = value.strip()

        if paragraph:
            yield paragraph

    @staticmethod
    def _clean_name(token: str) -> str:
        """Strip version, architecture qualifier and spaces from a name."""
        name = token.strip().split("(")[0].split("[")[0].split("<")[0]
        name = name.strip().split(" ")[0]
        return name.split(":")[0]

    @staticmethod
    def parse_depends_groups(depends_field: str) -> list:
        """Parse a Depends-like field into groups of alternatives.

        Parameters
        ----------
        depends_field : str
            The raw Depends/Pre-Depends field value.
        Returns
        -------
        list
            A list of groups; each group is a list of alternative names.
        """
        if not depends_field:
            return []

        groups = []
        for entry in depends_field.split(","):
            names = [
                DebMetadataParser._clean_name(alt) for alt in entry.split("|")
            ]
            names = [name for name in names if name]
            if names:
                groups.append(names)
        return groups

    @staticmethod
    def parse_depends(depends_field: str) -> list:
        """Parse the Depends field into the first alternative of each group.

        Parameters
        ----------
        depends_field : str
            The raw Depends field value from the control paragraph.
        Returns
        -------
        list
            A list of package names that are dependencies.
        """
        return [
            group[0]
            for group in DebMetadataParser.parse_depends_groups(depends_field)
        ]

    @staticmethod
    def parse_provides(provides_field: str) -> list:
        """Parse the Provides field into a list of virtual package names."""
        return [
            name for group in DebMetadataParser.parse_depends_groups(
                provides_field) for name in group
        ]

    @staticmethod
    def repo_base_url(repo_url: str) -> str:
        """Get the base URL of a Debian repository.

        Parameters
        ----------
        repo_url : str
            The full URL of the Debian repository.

        Returns
        -------
        str
            The base URL of the repository.
        """
        marker = "/dists/"
        index = repo_url.find(marker)
        if index == -1:
            return ensure_trailing_slash(repo_url)
        return ensure_trailing_slash(repo_url[:index])
