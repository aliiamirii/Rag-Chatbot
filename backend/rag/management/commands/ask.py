from django.conf import settings
from django.core.management.base import BaseCommand, CommandParser

from rag.chat import answer_stream
from rag.retrieval import retrieve


class Command(BaseCommand):
    help = "Ask a question against the indexed documents and stream the answer."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("question", help="The question to ask.")
        parser.add_argument(
            "--show-distances",
            action="store_true",
            help="Print the top-K chunks with their cosine distances (for tuning MAX_DISTANCE).",
        )
        parser.add_argument(
            "--no-answer", action="store_true", help="Only show distances; do not call the LLM."
        )

    def handle(self, *args: object, **options: object) -> None:
        question = str(options["question"])
        if options["show_distances"] or options["no_answer"]:
            self._show_distances(question)
        if options["no_answer"]:
            return
        for event in answer_stream(question):
            if event.type == "token":
                self.stdout.write(event.data["text"], ending="")
                self.stdout.flush()
            elif event.type == "sources":
                self.stdout.write("\n\nSources:")
                if not event.data["sources"]:
                    self.stdout.write("  (none)")
                for source in event.data["sources"]:
                    page = f", page {source['page']}" if source["page"] else ""
                    self.stdout.write(f"  - {source['filename']}{page}")
            elif event.type == "error":
                self.stderr.write(self.style.ERROR(f"\nError: {event.data['detail']}"))

    def _show_distances(self, question: str) -> None:
        threshold = settings.MAX_DISTANCE
        # max_distance=2 keeps every hit so we can show what the threshold would drop.
        result = retrieve(question, max_distance=2.0)
        self.stdout.write(f"Top {settings.TOP_K} chunks (MAX_DISTANCE = {threshold}):")
        if not result.chunks:
            self.stdout.write("  (the vector store is empty)")
        for chunk in result.chunks:
            kept = chunk.distance <= threshold
            mark = self.style.SUCCESS("kept   ") if kept else self.style.WARNING("dropped")
            page = f" p.{chunk.page}" if chunk.page else ""
            preview = " ".join(chunk.text.split())[:70]
            self.stdout.write(f"  {chunk.distance:.3f} {mark} {chunk.filename}{page}: {preview}")
        self.stdout.write("")
