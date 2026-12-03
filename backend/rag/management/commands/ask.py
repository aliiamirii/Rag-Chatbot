from django.core.management.base import BaseCommand, CommandParser

from rag.chat import answer_stream


class Command(BaseCommand):
    help = "Ask a question against the indexed documents and stream the answer."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("question", help="The question to ask.")

    def handle(self, *args: object, **options: object) -> None:
        question = str(options["question"])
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
