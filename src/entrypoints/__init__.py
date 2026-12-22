from fastapi.routing import APIRouter

from src.entrypoints import monitoring, runs, scenarios

router = APIRouter()
router.include_router(monitoring.router, tags=["Monitoring"])
router.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
router.include_router(runs.router, prefix="/runs", tags=["Runs"])

__all__ = ["router"]
