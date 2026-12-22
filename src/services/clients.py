from src.configs.envs import Config
from src.services.http_service import HttpService


def logger_client() -> HttpService:
    return HttpService(
        "Logger",
        Config.LOGGER_API_URL,
        Config.LOGGER_API_KEY,
        bypass_secret=Config.LOGGER_BYPASS_SECRET,
    )


def credits_client() -> HttpService:
    return HttpService(
        "Credits",
        Config.CREDITS_API_URL,
        Config.CREDITS_API_KEY,
        bypass_secret=Config.CREDITS_BYPASS_SECRET,
    )


def simulator_client() -> HttpService:
    return HttpService(
        "Simulator",
        Config.SIMULATOR_API_URL,
        Config.SIMULATOR_API_KEY,
        timeout=Config.SIMULATOR_TIMEOUT_SECONDS,
        bypass_secret=Config.SIMULATOR_BYPASS_SECRET,
    )
