"""Expected application failures, independent of the command-line interface."""


class ConfigError(Exception):
    """Invalid or unreadable configuration."""


class WorkspaceError(Exception):
    """Workspace setup cannot proceed safely."""


class ResourceError(Exception):
    """A resource cannot be acquired, validated, or used."""


class ResourceBlocked(ResourceError):
    """An upstream or platform prerequisite is unavailable."""
