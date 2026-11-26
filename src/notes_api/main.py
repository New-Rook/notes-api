import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from itertools import count
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from notes_api.models import Note, NoteCreate, NoteUpdate

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger("notes_api")

app = FastAPI(title="Notes API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def log_requests(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    start = time.perf_counter()
    status_code = 500  # what the client gets if the route crashes
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s -> %s in %.1f ms",
            request.method,
            request.url.path,
            status_code,
            duration_ms,
        )


ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
}


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = ERROR_CODES.get(exc.status_code, "http_error")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": code, "message": exc.detail}},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    fields = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "Some fields are invalid",
                "fields": fields,
            }
        },
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": {"code": "internal_error", "message": "Something went wrong"}
        },
    )


# In memory for now. Week 2 moves this into Postgres.
notes: dict[int, Note] = {}
_next_id = count(1)


@app.get("/notes")
def list_notes(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    q: str | None = None,
) -> list[Note]:
    results = list(notes.values())
    if q:
        print(notes)
        print(results)
        results = [note for note in results if q.lower() in note.title.lower()]
    return results[:limit]


@app.post("/notes", status_code=201)
def create_note(payload: NoteCreate) -> Note:
    note = Note(id=next(_next_id), created_at=datetime.now(UTC), **payload.model_dump())
    notes[note.id] = note
    return note


def get_note_or_404(note_id: int) -> Note:
    note = notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


NoteDep = Annotated[Note, Depends(get_note_or_404)]


@app.get("/notes/{note_id}")
def read_note(note: NoteDep) -> Note:
    return note


@app.patch("/notes/{note_id}")
def update_note(note: NoteDep, payload: NoteUpdate) -> Note:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    updated = note.model_copy(update=changes)
    notes[note.id] = updated
    return updated


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note: NoteDep) -> None:
    del notes[note.id]
