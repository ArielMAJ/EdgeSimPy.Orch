"""
Application's and its environment's configuration.
"""

import os


def catalog_url(name: str, commit: str) -> str:
    """Of one commit, which never changes. Without one, there is no catalog."""
    if not commit:
        return ""
    return f"https://raw.githubusercontent.com/ArielMAJ/{name}/{commit}"


class Config:
    """Base configuration."""

    ENVIRONMENT = os.getenv("ENVIRONMENT", "DEV")
    DEBUG = ENVIRONMENT == "DEV"
    TESTING = ENVIRONMENT == "TEST"

    HOST = os.getenv("APPLICATION_HOST", "127.0.0.1")
    PORT = int(os.getenv("APPLICATION_PORT", "3000"))
    WORKERS_COUNT = int(os.getenv("WORKERS_COUNT", "1"))
    RELOAD = os.getenv("RELOAD", "true").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    ENABLE_DOCS = os.getenv("ENABLE_DOCS", "false").lower() == "true"
    API_KEY: str = os.getenv("API_KEY")
    """Key other services must send to use this one."""

    LOGGER_API_URL: str = os.getenv("LOGGER_API_URL", "http://localhost:3002")
    LOGGER_API_KEY: str = os.getenv("LOGGER_API_KEY", "")

    LOGGER_BYPASS_SECRET: str = os.getenv("LOGGER_BYPASS_SECRET", "")
    """
    Opens Vercel's Deployment Protection of the other service, which refuses everyone
    without it. Only needed on Vercel.
    """

    CREDITS_API_URL: str = os.getenv("CREDITS_API_URL", "http://localhost:3005")
    CREDITS_API_KEY: str = os.getenv("CREDITS_API_KEY", "")
    CREDITS_BYPASS_SECRET: str = os.getenv("CREDITS_BYPASS_SECRET", "")

    SIMULATOR_API_URL: str = os.getenv("SIMULATOR_API_URL", "http://localhost:3003")
    SIMULATOR_API_KEY: str = os.getenv("SIMULATOR_API_KEY", "")
    SIMULATOR_BYPASS_SECRET: str = os.getenv("SIMULATOR_BYPASS_SECRET", "")
    SIMULATOR_TIMEOUT_SECONDS = int(os.getenv("SIMULATOR_TIMEOUT_SECONDS", "290"))
    """On Vercel the simulator only answers once the run finishes."""

    OWN_ALGORITHMS_COMMIT = ""
    """Of the algorithms written for this project. Empty until it is published"""
    GPL_ALGORITHMS_COMMIT = (
        "08a5203d92969095bc30f5f94e656b14bbe73d45f9ab74ab7114f125f5e3fa0d"
    )
    """Of the ones that started from code under the GPL. Both only change with a release
    of this, after those repositories publish theirs"""
    CATALOGS: tuple[str, ...] = (
        os.getenv("OWN_ALGORITHMS_URL")
        or catalog_url("EdgeSimPy.Algorithms.Own", OWN_ALGORITHMS_COMMIT),
        os.getenv("GPL_ALGORITHMS_URL")
        or catalog_url("EdgeSimPy.Algorithms.GPL", GPL_ALGORITHMS_COMMIT),
    )
    """Where the algorithms that come with the system are, in the order that people see
    them. An empty one isn't used"""


class TestConfig(Config):
    """Test configuration."""

    ENVIRONMENT = "test"
    TESTING = True
    DEBUG = False
    PRESERVE_CONTEXT_ON_EXCEPTION = False
