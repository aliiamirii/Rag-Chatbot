import hashlib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError, CommandParser

from rag.ingestion import ingest_file
from rag.parsers import parser_for_extension


class Command(BaseCommand):
    help = "Index files directly into the vector store (engine-level test helper)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("paths", nargs="+", type=Path)

    def handle(self, *args: object, **options: object) -> None:
        for path in options["paths"]:  # type: ignore[attr-defined]
            parser = parser_for_extension(path.suffix)
            if parser is None:
                raise CommandError(f"Unsupported file type: {path}")
            doc_id = "cli-" + hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:16]
            result = ingest_file(
                path, document_id=doc_id, filename=path.name, file_type=parser.file_type
            )
            self.stdout.write(f"{path.name}: {result.chunk_count} chunks")
