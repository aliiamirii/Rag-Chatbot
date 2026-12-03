from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from documents.models import Document
from rag.vectorstore import get_store

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("isolated_rag")]


@pytest.fixture
def client() -> APIClient:
    return APIClient()


def _file(fixtures_dir: Path, name: str, upload_name: str | None = None) -> SimpleUploadedFile:
    return SimpleUploadedFile(upload_name or name, (fixtures_dir / name).read_bytes())


def _upload(client: APIClient, *files: SimpleUploadedFile, type_: str | None = None) -> Any:
    data: dict[str, Any] = {"file": list(files)}
    if type_:
        data["type"] = type_
    return client.post("/api/documents/", data, format="multipart")


def test_upload_pdf_is_ingested(client: APIClient, fixtures_dir: Path) -> None:
    response = _upload(client, _file(fixtures_dir, "sample.pdf"))
    assert response.status_code == 201, response.json()
    (doc,) = response.json()
    assert doc["original_name"] == "sample.pdf"
    assert doc["file_type"] == "pdf"
    assert doc["status"] == "ready"
    assert doc["page_count"] == 2
    assert doc["chunk_count"] == get_store().count_document(doc["id"]) > 0


def test_upload_multiple_files(client: APIClient, fixtures_dir: Path) -> None:
    response = _upload(client, _file(fixtures_dir, "sample.docx"), _file(fixtures_dir, "sample.md"))
    assert response.status_code == 201
    assert {d["file_type"] for d in response.json()} == {"docx", "text"}
    assert all(d["status"] == "ready" for d in response.json())


def test_stored_filename_is_not_the_client_name(client: APIClient, fixtures_dir: Path) -> None:
    _upload(client, _file(fixtures_dir, "sample.md", "../../evil name.md"))
    document = Document.objects.get()
    assert document.original_name == "evil name.md"
    assert "evil" not in document.file.name
    assert document.file.name.startswith("documents/")


@pytest.mark.parametrize(
    ("name", "content", "type_", "message"),
    [
        ("virus.exe", b"MZ\x90\x00", None, "unsupported file type"),
        ("empty.txt", b"", None, "empty"),
        ("fake.pdf", b"hello, not a pdf", None, "does not look like a valid PDF"),
        ("fake.docx", b"PK\x03\x04garbage", None, "valid Word"),
        ("notes.md", b"# hi", "pdf", "only accepts PDF"),
    ],
)
def test_invalid_uploads_are_rejected(
    client: APIClient, name: str, content: bytes, type_: str | None, message: str
) -> None:
    response = _upload(client, SimpleUploadedFile(name, content), type_=type_)
    assert response.status_code == 400
    assert message in response.json()["detail"]
    assert Document.objects.count() == 0


def test_too_large_upload_is_rejected(client: APIClient, settings: Any) -> None:
    settings.MAX_UPLOAD_BYTES = 10
    response = _upload(client, SimpleUploadedFile("big.txt", b"x" * 11))
    assert response.status_code == 400
    assert "limit" in response.json()["detail"]


def test_missing_file_is_rejected(client: APIClient) -> None:
    response = client.post("/api/documents/", {}, format="multipart")
    assert response.status_code == 400
    assert "No file" in response.json()["detail"]


def test_one_bad_file_rejects_the_whole_batch(client: APIClient, fixtures_dir: Path) -> None:
    response = _upload(client, _file(fixtures_dir, "sample.md"), SimpleUploadedFile("x.exe", b"1"))
    assert response.status_code == 400
    assert Document.objects.count() == 0


def test_duplicate_upload_is_rejected(client: APIClient, fixtures_dir: Path) -> None:
    assert _upload(client, _file(fixtures_dir, "sample.md")).status_code == 201
    response = _upload(client, _file(fixtures_dir, "sample.md", "copy.md"))
    assert response.status_code == 409
    assert "already in your library" in response.json()["detail"]


def test_list_filters_by_type(client: APIClient, fixtures_dir: Path) -> None:
    _upload(client, _file(fixtures_dir, "sample.pdf"), _file(fixtures_dir, "sample.md"))
    assert len(client.get("/api/documents/").json()) == 2
    pdfs = client.get("/api/documents/?type=pdf").json()
    assert [d["file_type"] for d in pdfs] == ["pdf"]
    bad = client.get("/api/documents/?type=xlsx")
    assert bad.status_code == 400
    assert "Unknown type" in bad.json()["detail"]


def test_detail_and_404(client: APIClient, fixtures_dir: Path) -> None:
    (doc,) = _upload(client, _file(fixtures_dir, "sample.md")).json()
    assert client.get(f"/api/documents/{doc['id']}/").json()["id"] == doc["id"]
    missing = client.get("/api/documents/00000000-0000-0000-0000-000000000000/")
    assert missing.status_code == 404
    assert "detail" in missing.json()


def test_delete_removes_row_file_and_chunks(client: APIClient, fixtures_dir: Path) -> None:
    (doc,) = _upload(client, _file(fixtures_dir, "sample.pdf")).json()
    path = Path(Document.objects.get(pk=doc["id"]).file.path)
    assert path.exists() and get_store().count_document(doc["id"]) > 0

    response = client.delete(f"/api/documents/{doc['id']}/")
    assert response.status_code == 204
    assert not Document.objects.filter(pk=doc["id"]).exists()
    assert not path.exists()
    assert get_store().count_document(doc["id"]) == 0


def test_scanned_pdf_ends_failed(client: APIClient, fixtures_dir: Path) -> None:
    (doc,) = _upload(client, _file(fixtures_dir, "blank.pdf")).json()
    assert doc["status"] == "failed"
    assert doc["error_message"] == "No extractable text. Scanned PDFs are not supported yet."
    assert doc["chunk_count"] == 0


def test_embedding_failure_marks_failed(
    client: APIClient, fixtures_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from rag.embeddings import EmbeddingError

    def broken(texts: object) -> list[list[float]]:
        raise EmbeddingError("Cannot reach Ollama at http://localhost:11434.")

    monkeypatch.setattr("rag.ingestion.embed_texts", broken)
    (doc,) = _upload(client, _file(fixtures_dir, "sample.md")).json()
    assert doc["status"] == "failed"
    assert "Cannot reach Ollama" in doc["error_message"]
    assert get_store().count_document(doc["id"]) == 0


def test_rerunning_ingestion_is_safe(client: APIClient, fixtures_dir: Path) -> None:
    from documents.services import run_ingestion

    (doc,) = _upload(client, _file(fixtures_dir, "sample.pdf")).json()
    run_ingestion(doc["id"])
    run_ingestion(doc["id"])
    document = Document.objects.get(pk=doc["id"])
    assert document.status == "ready"
    assert get_store().count_document(doc["id"]) == document.chunk_count


def test_ingesting_a_deleted_document_is_a_no_op(client: APIClient) -> None:
    from documents.services import run_ingestion

    run_ingestion("00000000-0000-0000-0000-000000000000")  # must not raise
