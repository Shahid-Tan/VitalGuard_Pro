"""Read-only API for synthetic signal integrity demonstrations."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
if __package__:
    from .signal_quality import demo_report
else:
    from signal_quality import demo_report

router = APIRouter(prefix="/api/v1/quality-lab")

@router.get("/demo/{scenario}")
def demo(scenario: str):
    try:
        report = demo_report(scenario)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return JSONResponse(report, headers={"Cache-Control": "no-store"})
