from src.configs.envs import Config
from src.services.http_service import HttpService


def logger_client() -> HttpService:
    return HttpService("Logger", Config.LOGGER_API_URL, Config.LOGGER_API_KEY)


def simulator_client() -> HttpService:
    return HttpService(
        "Simulator",
        Config.SIMULATOR_API_URL,
        Config.SIMULATOR_API_KEY,
        timeout=Config.SIMULATOR_TIMEOUT_SECONDS,
    )
