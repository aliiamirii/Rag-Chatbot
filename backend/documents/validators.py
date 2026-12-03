"""Upload validation. File types come from the parser registry only."""

import hashlib
import zipfile
from dataclasses import dataclass
from pathlib import PurePath

from django.conf import settings
from django.core.files import File

from rag.parsers import Parser, all_extensions, get_parser, parser_for_extension

SIGNATURE_BYTES = 1024


class UploadRejected(Exception):
    """A user-readable reason why a file was refused."""


@dataclass(frozen=True)
class ValidatedUpload:
    file: File
    name: str
    parser: Parser
    sha256: str
    size: int


def _display_name(file: File) -> str:
    # Keep only the final path component; browsers sometimes send paths.
    name = PurePath(str(file.name or "").replace("\\", "/")).name.strip()
    return name[:255] or "unnamed"


def _hash_and_head(file: File) -> tuple[str, bytes]:
    digest = hashlib.sha256()
    head = b""
    file.seek(0)
    for block in file.chunks():
        if len(head) < SIGNATURE_BYTES:
            head += block[: SIGNATURE_BYTES - len(head)]
        digest.update(block)
    file.seek(0)
    return digest.hexdigest(), head


def _is_word_document(file: File) -> bool:
    try:
        with zipfile.ZipFile(file) as archive:
            return "word/document.xml" in archive.namelist()
    except zipfile.BadZipFile:
        return False
    finally:
        file.seek(0)


def validate_upload(file: File, expected_type: str | None = None) -> ValidatedUpload:
    name = _display_name(file)
    extension = PurePath(name).suffix.lower()
    parser = parser_for_extension(extension)
    if parser is None:
        allowed = ", ".join(all_extensions())
        raise UploadRejected(f"{name}: unsupported file type. Allowed: {allowed}.")

    if expected_type and parser.file_type != expected_type:
        expected = get_parser(expected_type)
        raise UploadRejected(
            f"{name}: this page only accepts {expected.label} files "
            f"({', '.join(expected.extensions)})."
        )

    size = int(file.size or 0)
    if size == 0:
        raise UploadRejected(f"{name}: the file is empty.")
    if size > settings.MAX_UPLOAD_BYTES:
        raise UploadRejected(f"{name}: larger than the {settings.MAX_UPLOAD_MB} MB limit.")

    sha256, head = _hash_and_head(file)
    if not parser.signature_ok(head):
        raise UploadRejected(f"{name}: the content does not look like a valid {parser.label} file.")
    if parser.file_type == "docx" and not _is_word_document(file):
        raise UploadRejected(f"{name}: the content does not look like a valid Word document.")

    return ValidatedUpload(file=file, name=name, parser=parser, sha256=sha256, size=size)
