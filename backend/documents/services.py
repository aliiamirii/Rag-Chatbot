"""Document lifecycle: create (and queue ingestion), ingest, delete."""

import logging
import threading
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import IntegrityError, close_old_connections, transaction

from documents.models import Document
from documents.validators import UploadRejected, ValidatedUpload, validate_upload
from rag.embeddings import EmbeddingError
from rag.ingestion import IngestionCancelled, IngestionError, ingest_file
from rag.parsers import ParserError
from rag.vectorstore import get_store

logger = logging.getLogger(__name__)


class DuplicateDocument(Exception):
    """The same file content is already in the library."""


# --- background execution ----------------------------------------------------

_executor: ThreadPoolExecutor | None = None
_executor_lock = threading.Lock()
_resumed = False


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(
                max_workers=settings.INGESTION_WORKERS, thread_name_prefix="ingest"
            )
        return _executor


def schedule_ingestion(document_id: str) -> None:
    if getattr(settings, "INGESTION_RUN_SYNC", False):
        run_ingestion(document_id)
    else:
        _get_executor().submit(_run_in_thread, document_id)


def _run_in_thread(document_id: str) -> None:
    try:
        run_ingestion(document_id)
    except Exception:
        # run_ingestion records failures itself; this only fires if even that failed
        # (e.g. the database was unavailable). Never let a worker die silently.
        logger.exception("Ingestion job for %s crashed", document_id)
        try:
            _set_failed(document_id, "Processing crashed unexpectedly. Check the server log.")
        except Exception:
            logger.exception("Could not mark %s as failed", document_id)
    finally:
        close_old_connections()


def resume_pending_ingestion() -> None:
    """Re-queue documents left in `processing` by a server restart (once per process)."""
    global _resumed
    with _executor_lock:
        if _resumed:
            return
        _resumed = True
    for document_id in Document.objects.filter(status=Document.Status.PROCESSING).values_list(
        "id", flat=True
    ):
        logger.info("Resuming ingestion of %s", document_id)
        schedule_ingestion(str(document_id))


# --- ingestion job -------------------------------------------------------------


def _set_failed(document_id: str, message: str) -> None:
    # `update()` (not `save()`) so a deleted document is never re-created.
    Document.objects.filter(pk=document_id).update(
        status=Document.Status.FAILED, error_message=message, chunk_count=0
    )


def run_ingestion(document_id: str) -> None:
    """Idempotent ingestion job: safe to run again, and safe if the doc is deleted meanwhile."""
    document = Document.objects.filter(pk=document_id).first()
    if document is None:
        return
    Document.objects.filter(pk=document_id).update(
        status=Document.Status.PROCESSING, error_message=""
    )

    def still_exists() -> bool:
        return Document.objects.filter(pk=document_id).exists()

    try:
        result = ingest_file(
            Path(document.file.path),
            document_id=str(document.id),
            filename=document.original_name,
            file_type=document.file_type,
            should_continue=still_exists,
        )
    except IngestionCancelled:
        logger.info("Ingestion of %s cancelled: document deleted", document_id)
        return
    except (IngestionError, ParserError, EmbeddingError) as exc:
        _set_failed(document_id, str(exc))
        return
    except Exception as exc:  # noqa: BLE001 - every failure must be visible to the user
        logger.exception("Unexpected ingestion failure for %s", document_id)
        _set_failed(document_id, f"Unexpected error while processing the file: {exc}")
        return

    updated = Document.objects.filter(pk=document_id).update(
        status=Document.Status.READY,
        chunk_count=result.chunk_count,
        page_count=result.page_count,
        error_message="",
    )
    if not updated:  # deleted right after the last batch
        get_store().delete_document(str(document_id))


# --- create / delete ------------------------------------------------------------


def _check_duplicates(uploads: Sequence[ValidatedUpload]) -> None:
    seen: dict[str, str] = {}
    for upload in uploads:
        if upload.sha256 in seen:
            raise DuplicateDocument(
                f"{upload.name}: same content as {seen[upload.sha256]} in this upload."
            )
        seen[upload.sha256] = upload.name
    existing = Document.objects.filter(sha256__in=seen).first()
    if existing is not None:
        name = seen[existing.sha256]
        raise DuplicateDocument(
            f"{name}: already in your library as '{existing.original_name}'. "
            "Delete it first if you want to upload it again."
        )


def create_documents(
    files: Sequence[File], expected_type: str | None = None, *, schedule: bool = True
) -> list[Document]:
    """Validate all files first (all-or-nothing), store them, then queue ingestion."""
    if not files:
        raise UploadRejected("No file was provided. Send it in the 'file' field.")
    uploads = [validate_upload(f, expected_type) for f in files]
    _check_duplicates(uploads)

    created: list[Document] = []
    try:
        with transaction.atomic():
            for upload in uploads:
                document = Document(
                    original_name=upload.name,
                    file_type=upload.parser.file_type,
                    size_bytes=upload.size,
                    sha256=upload.sha256,
                )
                document.file.save(upload.name, upload.file, save=False)
                created.append(document)
                document.save()
    except IntegrityError as exc:  # a concurrent upload of the same file won the race
        for document in created:
            document.file.delete(save=False)
        raise DuplicateDocument("This file is already in your library.") from exc
    except BaseException:
        for document in created:
            document.file.delete(save=False)
        raise

    if schedule:
        for document in created:
            schedule_ingestion(str(document.id))
    return created


def delete_document(document: Document) -> None:
    """Remove chunks, then the stored file, then the row.

    A running ingestion job notices the row is gone and cleans up after itself.
    """
    document_id = str(document.id)
    get_store().delete_document(document_id)
    if document.file:
        document.file.delete(save=False)
    document.delete()
    # Catch chunks a running job may have written between the two steps above.
    get_store().delete_document(document_id)
