"""
Application's and its environment's configuration.
"""

import os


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

    ALGORITHMS_COMMIT = (
        "c80bf93ae13d1a6724daedf460f2612277eabb1ea24c609a9256b7fb6d4ce002"
    )
    """Of the algorithms with another license. It only changes with a release of this"""
    ALGORITHMS_URL: str = os.getenv(
        "ALGORITHMS_URL",
        "https://raw.githubusercontent.com/ArielMAJ/EdgeSimPy.Algorithms/"
        + ALGORITHMS_COMMIT,
    )


class TestConfig(Config):
    """Test configuration."""

    ENVIRONMENT = "test"
    TESTING = True
    DEBUG = False
    PRESERVE_CONTEXT_ON_EXCEPTION = False
