"""WebSocket progress endpoint with automatic disconnect cancellation."""

import asyncio
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.jobs import job_manager
from app.core.errors import AppError

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/download/{job_id}")
async def download_progress_ws(websocket: WebSocket, job_id: str):
    """
    Push job snapshots every 500ms when changed.
    When client disconnects (tab/window closed), automatically cancel any ongoing download!
    """
    await websocket.accept()

    try:
        # Check initial existence
        try:
            job_manager.get(job_id)
        except AppError:
            await websocket.send_json({
                "error": {
                    "code": "JOB_NOT_FOUND",
                    "message": "This download no longer exists.",
                    "hint": "Start it again.",
                }
            })
            await websocket.close(code=4404)
            return

        last_payload = None

        while True:
            try:
                snap = job_manager.snapshot(job_id)
            except AppError:
                break

            current_payload = snap.model_dump(mode="json")

            if current_payload != last_payload:
                await websocket.send_json(current_payload)
                last_payload = current_payload

            if snap.status in ("completed", "failed", "cancelled"):
                logger.info(f"WebSocket closing for terminal job {job_id} ({snap.status})")
                await websocket.close(code=1000)
                break

            await asyncio.sleep(0.5)

    except WebSocketDisconnect:
        logger.info(f"Client disconnected from WebSocket for job {job_id}. Checking if cancellation is needed...")
        try:
            job = job_manager.get(job_id)
            if job.status in ("downloading", "processing", "queued"):
                print(f"\n[TAB CLOSED] Browser tab closed by user. Auto-cancelling job {job_id} in CMD...")
                job_manager.cancel(job_id)
        except Exception as e:
            logger.warning(f"Error auto-cancelling job {job_id} on tab close: {e}")

    except Exception as e:
        logger.warning(f"Error in progress WebSocket for job {job_id}: {e}")
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
