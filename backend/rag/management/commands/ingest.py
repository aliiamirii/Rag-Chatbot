from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError, CommandParser

from documents import services
from documents.models import Document
from documents.validators import UploadRejected


class Command(BaseCommand):
    help = "Add local files to the library and index them (ingestion runs in the foreground)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("paths", nargs="+", type=Path)

    def handle(self, *args: object, **options: object) -> None:
        paths: list[Path] = options["paths"]  # type: ignore[assignment]
        for path in paths:
            if not path.is_file():
                raise CommandError(f"Not a file: {path}")
            with path.open("rb") as handle:
                try:
                    (document,) = services.create_documents(
                        [File(handle, name=path.name)], schedule=False
                    )
                except (UploadRejected, services.DuplicateDocument) as exc:
                    self.stderr.write(self.style.WARNING(str(exc)))
                    continue
            services.run_ingestion(str(document.id))
            document.refresh_from_db()
            line = f"{document.original_name}: {document.status} ({document.chunk_count} chunks)"
            if document.status == Document.Status.FAILED:
                line += f" - {document.error_message}"
            self.stdout.write(line)
