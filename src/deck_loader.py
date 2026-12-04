import csv
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from deck import Deck
from flashcard import Flashcard


DECKS_DIRECTORY = "decks"
CSV_FIELDS = ("question", "answer", "difficulty", "stability", "last_reviewed", "due_at")
ENCODING = "utf-8"

class DeckLoader:
    def __init__(self):
        pass

    def create_deck(self, name):
        Path(DECKS_DIRECTORY).mkdir(exist_ok=True)
        deck = Path(DECKS_DIRECTORY) / f"{name}.csv"
        if not deck.exists():
            deck.write_text(",".join(CSV_FIELDS) + "\n", encoding=ENCODING)

    def list_decks(self):
        decks = []
        for deck in Path(DECKS_DIRECTORY).glob("*.csv"):
            if deck.is_file():
                decks.append(deck.stem) #`.stem` gives the filename without its extension
        return decks

    def load_deck(self, name):
        deck = Deck(name)
        path = Path(DECKS_DIRECTORY) / f"{name}.csv"
        with path.open(encoding=ENCODING, newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                card = Flashcard(row["question"], row["answer"])
                if row.get("difficulty"):
                    card.difficulty = float(row["difficulty"])
                if row.get("stability"):
                    card.stability = float(row["stability"])
                if row.get("last_reviewed"):
                    card.last_reviewed = datetime.fromisoformat(row["last_reviewed"])
                if row.get("due_at"):
                    card.due_at = datetime.fromisoformat(row["due_at"])
                deck.cards.append(card)
        return deck

    def save_deck(self, deck: Deck):
        path = Path(DECKS_DIRECTORY) / f"{deck.name}.csv"
        with NamedTemporaryFile("w", dir=path.parent, encoding=ENCODING, newline="", delete=False) as file:
            temporary_path = Path(file.name)
            try:
                writer = csv.writer(file)
                writer.writerow(CSV_FIELDS)
                for card in deck.cards:
                    writer.writerow([
                        card.question, card.answer, card.difficulty, card.stability,
                        card.last_reviewed.isoformat() if card.last_reviewed else "",
                        card.due_at.isoformat() if card.due_at else "",
                    ])
                file.close()
                temporary_path.replace(path)
            finally:
                temporary_path.unlink(missing_ok=True)
