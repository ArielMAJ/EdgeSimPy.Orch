from fastapi.routing import APIRouter

from src.entrypoints import accounts, admin, algorithms, runs, scenarios

router = APIRouter()
router.include_router(admin.router, tags=["Admin"])
router.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])
router.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
router.include_router(algorithms.router, prefix="/algorithms", tags=["Algorithms"])
router.include_router(runs.router, prefix="/runs", tags=["Runs"])

__all__ = ["router"]
