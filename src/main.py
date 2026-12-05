from datetime import datetime, timezone

from deck_loader import DeckLoader
from flashcard import Flashcard
from fsrs_algorithm import FsrsAlgorithm, Rating
from scheduler import Scheduler


DEFAULT_WEIGHTS = (
    0.5, 1.5, 4.0, 14.0, 5.0, 1.0, 0.9, 0.03, 1.6,
    0.14, 1.0, 2.1, 0.08, 0.32, 1.6, 0.23, 2.9,
)


class App:
    def __init__(self, loader=None, scheduler=None):
        self.scheduler = Scheduler(FsrsAlgorithm(DEFAULT_WEIGHTS)) if scheduler is None else scheduler
        self.current_page = "welcome"
        self.adding_card = False
        self.review_cards = []
        self.current_deck = None
        self.card_index = 0
        self.loader = DeckLoader() if loader is None else loader

    def loop(self):
        keep_going = True
        while keep_going:
            self.router()

    def router(self):
        pages = {
            "welcome": self.page_welcome,
            "deck_selector": self.page_deck_selector,
            "deck_editor": self.page_deck_editor,
            "deck_content_editor": self.page_deck_content_editor,
            "deck_review": self.page_deck_review,
        }
        if self.current_page in pages:
            print()
            pages[self.current_page]()
        else: self.page_not_found()

    def page_not_found(self):
        # print("404: Page not found")
        # self.current_page = "welcome"
        pass

    def page_welcome(self):
        choice = input("Welcome!\n1. Select a deck\n2. Create a deck\n3. Add a card\nEnter your choice: ")
        self.adding_card = choice == "3"
        if choice in ("1", "3"):
            self.current_page = "deck_selector"
        elif choice == "2":
            name = input("Deck name: ").strip()
            if not name or "/" in name or "\\" in name or "\x00" in name:
                print("Enter a deck name without path separators.")
                return
            self.loader.create_deck(name)
            self.current_page = "deck_selector"

    def page_deck_selector(self):
        decks = self.loader.list_decks()
        for number, name in enumerate(decks, start=1):
            print(f"{number}. {name}")
        choice = input("Select a deck by number: ").strip()
        for number, name in enumerate(decks, start=1):
            if choice == str(number):
                self.current_deck = self.loader.load_deck(name)
                self.card_index = 0
                self.current_page = "deck_content_editor" if self.adding_card else "deck_review"
                break

    def page_deck_editor(self):
        pass

    def page_deck_content_editor(self):
        question = input("Question: ").strip()
        answer = input("Answer: ").strip()
        if not question or not answer:
            print("Enter both a question and an answer.")
            return
        self.current_deck.add_card(Flashcard(question, answer))
        self.loader.save_deck(self.current_deck)
        self.current_page = "welcome"

    def page_deck_review(self):
        if self.current_deck is None:
            self.current_page = "deck_selector"
            return
        if self.card_index == 0:
            self.review_cards = self.current_deck.get_due_cards(datetime.now(timezone.utc))
        print(f"Reviewing {self.current_deck.name}")
        if self.card_index >= len(self.review_cards):
            print("Review complete" if self.review_cards else "No cards due")
            self.current_page = "deck_selector"
            return
        card = self.review_cards[self.card_index]
        print(card.question)
        input("Press Enter to reveal the answer.")
        print(card.answer)
        while True:
            choice = input("Rate your recall (1 Again, 2 Hard, 3 Good, 4 Easy): ").strip()
            if choice in ("1", "2", "3", "4"):
                break
            print("Enter a number from 1 to 4.")
        self.scheduler.review(card, Rating(int(choice)))
        self.loader.save_deck(self.current_deck)
        self.card_index += 1

if __name__ == "__main__":
    app = App()
    app.loop()
