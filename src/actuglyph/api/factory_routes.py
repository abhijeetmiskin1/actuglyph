"""FastAPI routes for the ActuGlyph Harbor v0.25.0 Coding Task Factory."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from actuglyph.task_factory import (
    CodingTaskFactory,
    ExecutionBackend,
    ExecutionMode,
)

router = APIRouter(prefix="/v1/factory", tags=["coding-task-factory"])


def _factory() -> CodingTaskFactory:
    return CodingTaskFactory()


class GenerateTasksRequest(BaseModel):
    task_ids: Optional[List[str]] = Field(
        default=None,
        description="Optional list of candidate task IDs to generate; omit to generate all 5 Click tasks.",
    )
    validate_after: bool = True


class ExecuteTaskRequest(BaseModel):
    mode: ExecutionMode = ExecutionMode.ORACLE
    backend: ExecutionBackend = ExecutionBackend.LOCAL_WORKTREE


class ReproducibilityRequest(BaseModel):
    runs: int = Field(default=2, ge=2, le=5)


@router.get("/status")
def factory_status() -> Dict[str, Any]:
    try:
        return _factory().runtime_status()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/repository")
def factory_repository() -> Dict[str, Any]:
    try:
        return _factory().analyze_repository().model_dump()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/candidates")
def factory_candidates() -> Dict[str, Any]:
    try:
        cands = _factory().list_candidates()
        return {"count": len(cands), "candidates": [c.model_dump() for c in cands]}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/generate")
def factory_generate(req: GenerateTasksRequest) -> Dict[str, Any]:
    try:
        records = _factory().generate_tasks(
            task_ids=req.task_ids,
            validate_after=req.validate_after,
        )
        return {
            "generated_count": len(records),
            "tasks": [r.model_dump() for r in records],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/tasks")
def factory_list_tasks() -> Dict[str, Any]:
    tasks = _factory().list_tasks()
    return {"count": len(tasks), "tasks": [t.model_dump() for t in tasks]}


@router.get("/tasks/{task_id}")
def factory_task_detail(task_id: str, include_solution: bool = False) -> Dict[str, Any]:
    try:
        return _factory().get_task_detail(task_id, include_solution=include_solution)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/validate")
def factory_validate_task(task_id: str) -> Dict[str, Any]:
    try:
        return _factory().validate_task(task_id).model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/execute")
def factory_execute_task(task_id: str, req: ExecuteTaskRequest) -> Dict[str, Any]:
    try:
        return _factory().execute_task(
            task_id,
            mode=req.mode,
            backend=req.backend,
        ).model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/reproducibility")
def factory_reproducibility(task_id: str, req: ReproducibilityRequest) -> Dict[str, Any]:
    try:
        return _factory().check_reproducibility(task_id, runs=req.runs).model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/export")
def factory_export_zip() -> FileResponse:
    zip_path = _factory().export_zip()
    return FileResponse(
        path=str(zip_path),
        media_type="application/zip",
        filename="actuglyph-harbor-tasks.zip",
    )
