from unittest.mock import Mock, patch

import pytest

from deck_loader import DeckLoader
from deck import Deck
from flashcard import Flashcard
from fsrs_algorithm import Rating
from main import App
from scheduler import Scheduler

# asks user to select deck
#   call loader

def test_welcome_selects_deck_selector_when_user_enters_one():
    app = App()

    with patch("builtins.input", return_value="1"):
        app.page_welcome()

    assert app.current_page == "deck_selector"


def test_welcome_opens_deck_selector_for_adding_a_card():
    app = App()
    with patch("builtins.input", return_value="3") as prompt:
        app.page_welcome()

    assert app.current_page == "deck_selector"
    assert app.adding_card
    assert "3. Add a card" in prompt.call_args.args[0]


def test_loop_keeps_calling_router():
    class StopLoop(Exception): # exceptions interrupts python's loops
        pass

    app = App()
    with patch.object(app, "router", side_effect=[None, None, StopLoop]) as router: #replaces `app.router` with a mock
        with pytest.raises(StopLoop):
            app.loop()

    assert router.call_count == 3

def test_router_opens_welcome_page_on_startup():
    app = App()

    with patch.object(app, "page_welcome") as welcome:
        app.router()

    welcome.assert_called_once_with()

# capsys is a built-in pytest thing that captures text printed to the console
def test_deck_selector_displays_available_decks(capsys):
    loader = Mock(spec=DeckLoader)
    loader.list_decks.return_value = ["Biology", "Swedish"]
    app = App(loader=loader)

    with patch("builtins.input", return_value="1"):
        app.page_deck_selector()

    output = capsys.readouterr().out
    assert "Biology" in output
    assert "Swedish" in output


def test_deck_selector_numbers_choices_starting_at_one(capsys):
    loader = Mock(spec=DeckLoader)
    loader.list_decks.return_value = ["Biology", "Swedish"]
    app = App(loader=loader)

    with patch("builtins.input", return_value="1"):
        app.page_deck_selector()

    lines = capsys.readouterr().out.splitlines()
    assert "1. Biology" in lines
    assert "2. Swedish" in lines


def test_deck_selector_loads_second_deck_when_user_enters_two():
    loader = Mock(spec=DeckLoader)
    loader.list_decks.return_value = ["Biology", "Swedish"]
    app = App(loader=loader)

    with patch("builtins.input", return_value="2"):
        app.page_deck_selector()

    loader.load_deck.assert_called_once_with("Swedish")


def test_add_card_opens_editor_for_selected_deck():
    loader = Mock(spec=DeckLoader)
    loader.list_decks.return_value = ["Biology", "Swedish"]
    app = App(loader=loader)

    with patch("builtins.input", side_effect=["3", "2"]):
        app.router()
        app.router()

    loader.load_deck.assert_called_once_with("Swedish")
    assert app.current_deck is loader.load_deck.return_value
    assert app.current_page == "deck_content_editor"


def test_selecting_a_deck_opens_deck_review():
    loader = Mock(spec=DeckLoader)
    loader.list_decks.return_value = ["Biology"]
    app = App(loader=loader)
    app.current_page = "deck_selector"

    with patch("builtins.input", return_value="1"):
        app.page_deck_selector()

    assert app.current_page == "deck_review"


def test_deck_review_displays_selected_deck_name(capsys):
    app = App()
    app.current_deck = Deck("Testing")

    app.page_deck_review()

    assert "Reviewing Testing" in capsys.readouterr().out


def test_reviewing_an_empty_deck_returns_to_deck_selector():
    app = App()
    app.current_page = "deck_review"
    app.current_deck = Deck("Biology")

    app.page_deck_review()

    assert app.current_page == "deck_selector"


def test_deck_review_displays_first_card_question(capsys):
    app = App(loader=Mock(spec=DeckLoader))
    deck = Deck("Software Testing")
    deck.add_card(Flashcard("What is a unit test?", "A test which examines the functionality of the smallest parts of a software system"))
    app.current_deck = deck

    with patch("builtins.input", side_effect=["", "3"]):
        app.page_deck_review()

    assert "What is a unit test?" in capsys.readouterr().out


def test_deck_review_reveals_answer_after_enter(capsys):
    app = App(loader=Mock(spec=DeckLoader))
    deck = Deck("Capitals")
    deck.add_card(Flashcard("Capital of Sweden?", "Stockholm"))
    app.current_deck = deck

    def press_enter(prompt):
        if "Rate your recall" in prompt:
            assert "Stockholm" in capsys.readouterr().out
            return "3"
        before_enter = capsys.readouterr().out
        assert "Capital of Sweden?" in before_enter
        assert "Stockholm" not in before_enter
        return ""

    with patch("builtins.input", side_effect=press_enter) as prompt:
        app.page_deck_review()

    assert prompt.call_count == 2
    assert deck.cards[0].due_at is not None


def test_deck_review_advances_to_second_card(capsys):
    app = App(loader=Mock(spec=DeckLoader))
    deck = Deck("Capitals")
    deck.add_card(Flashcard("Capital of Sweden?", "Stockholm"))
    deck.add_card(Flashcard("Capital of Norway?", "Oslo"))
    app.current_deck = deck
    app.current_page = "deck_review"

    with patch("builtins.input", side_effect=["", "3", "", "3"]):
        app.router()
        capsys.readouterr()
        app.router()

    assert "Capital of Norway?" in capsys.readouterr().out


def test_finishing_a_deck_displays_review_complete(capsys):
    app = App(loader=Mock(spec=DeckLoader))
    deck = Deck("Capitals")
    deck.add_card(Flashcard("Capital of Sweden?", "Stockholm"))
    app.current_deck = deck
    app.current_page = "deck_review"

    with patch("builtins.input", side_effect=["", "3"]):
        app.router()
        app.router()

    assert "Review complete" in capsys.readouterr().out


def test_user_can_create_a_deck_and_see_it_in_the_selector(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    app = App()

    with patch("builtins.input", side_effect=["2", "Data Structures"]):
        app.router()

    assert app.current_page == "deck_selector"
    assert DeckLoader().list_decks() == ["Data Structures"]

    with patch("builtins.input", return_value="1"):
        app.router()

    assert "1. Data Structures" in capsys.readouterr().out
    assert app.current_deck.name == "Data Structures"

@pytest.mark.parametrize("rating", list(Rating))
def test_deck_review_retries_invalid_rating_then_reviews_card_once(rating):
    scheduler = Mock(spec=Scheduler)
    app = App(loader=Mock(spec=DeckLoader), scheduler=scheduler)
    app.current_deck = Deck("Capitals")
    card = Flashcard("Capital of Sweden?", "Stockholm")
    app.current_deck.add_card(card)

    with patch("builtins.input", side_effect=["", "invalid", str(rating.value)]):
        app.page_deck_review()

    scheduler.review.assert_called_once_with(card, rating)
    assert app.card_index == 1


def test_review_survives_reopening_a_legacy_deck(tmp_path, monkeypatch, capsys):
    from datetime import datetime, timezone
    from fsrs_algorithm import FsrsAlgorithm
    from main import DEFAULT_WEIGHTS

    monkeypatch.chdir(tmp_path)
    loader = DeckLoader()
    loader.create_deck("Capitals")
    (tmp_path / "decks/Capitals.csv").write_text("question,answer\nSweden?,Stockholm\nNorway?,Oslo\n")
    deck = loader.load_deck("Capitals")
    scheduler = Scheduler(FsrsAlgorithm(DEFAULT_WEIGHTS))
    now = datetime(2099, 1, 1, tzinfo=timezone.utc)
    scheduler.review(deck.cards[0], Rating.GOOD, now)
    loader.save_deck(deck)
    restored = loader.load_deck("Capitals")
    assert vars(restored.cards[0]) == vars(deck.cards[0])

    app = App()
    app.current_deck = restored
    with patch("builtins.input", side_effect=["", "3"]):
        app.page_deck_review()
    output = capsys.readouterr().out
    assert "Norway?" in output
    assert "Sweden?" not in output
    reopened = loader.load_deck("Capitals")
    assert len(reopened.cards) == 2
    assert reopened.get_due_cards(datetime.now(timezone.utc)) == []


def test_editor_adds_and_saves_a_card():
    loader = Mock(spec=DeckLoader)
    deck = Deck("Capitals")
    app = App(loader=loader)
    app.current_deck = deck
    app.current_page = "deck_content_editor"

    with patch("builtins.input", side_effect=["Capital of Sweden?", "Stockholm"]):
        app.router()

    card, = deck.cards
    assert isinstance(card, Flashcard)
    assert (card.question, card.answer) == ("Capital of Sweden?", "Stockholm")
    loader.save_deck.assert_called_once_with(deck)
    assert app.current_page == "welcome"


@pytest.mark.parametrize("question, answer", [
    ("", "Stockholm"),
    ("   ", "Stockholm"),
    ("Capital of Sweden?", ""),
    ("Capital of Sweden?", "   "),
])
def test_editor_rejects_blank_fields(question, answer, capsys):
    loader = Mock(spec=DeckLoader)
    app = App(loader=loader)
    app.current_deck = Deck("Capitals")
    app.current_page = "deck_content_editor"

    with patch("builtins.input", side_effect=[question, answer]):
        app.router()

    assert app.current_deck.cards == []
    loader.save_deck.assert_not_called()
    assert app.current_page == "deck_content_editor"
    assert "Enter both a question and an answer" in capsys.readouterr().out
