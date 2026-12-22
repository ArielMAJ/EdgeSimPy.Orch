from fastapi.routing import APIRouter

from src.entrypoints import accounts, runs, scenarios

router = APIRouter()
router.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])
router.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
router.include_router(runs.router, prefix="/runs", tags=["Runs"])

__all__ = ["router"]
