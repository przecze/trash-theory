# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

# card costs: copper: 0, silver: 3, gold: 6, estate: 2, duchy: 5, province: 8, chapel: 2

import random
from enum import Enum, auto
from typing import Optional


class Card(Enum):
    copper = auto()
    silver = auto()
    gold = auto()
    estate = auto()
    duchy = auto()
    province = auto()
    chapel = auto()


CARD_COST = {
    Card.copper: 0,
    Card.silver: 3,
    Card.gold: 6,
    Card.estate: 2,
    Card.duchy: 5,
    Card.province: 8,
    Card.chapel: 2,
}


class Result(Enum):
    A_WINS = auto()
    B_WINS = auto()
    TIE = auto()


class InvalidAction(Exception):
    pass


class Strategy:
    def trash(self, hand: list[Card], deck: "Deck", provinces_count: int, turn: int) -> list[int]:
        """Return indices of cards in hand to trash (only called when Chapel is in hand)."""
        return []

    def play(self, hand: list[Card], deck: "Deck", provinces_count: int, turn: int, cash: int) -> Optional[Card]:  # noqa: ARG002
        """Return a card to buy, or None."""
        return None


class Deck:
    def start():
        return Deck([Card.estate] * 3 + [Card.copper] * 7)

    def __init__(self, cards: list[Card]):
        self._draw = cards
        self._discard = []

    def shuffle(self):
        self._discard = random.sample(self._discard, len(self._discard))
        self._draw, self._discard = self._discard, []

    def draw(self, start_coppers: Optional[int] = None) -> list[Card]:
        if start_coppers is not None:
            start_estates = 5 - start_coppers
            hand = [Card.copper] * start_coppers + [Card.estate] * start_estates
            self._draw = [Card.estate] * (3 - start_estates) + [Card.copper] * (7 - start_coppers)
        else:
            hand = []
            for i in range(5):
                if self._draw:
                    hand.append(self._draw.pop(0))
                else:
                    self.shuffle()
                    hand.append(self._draw.pop(0))
        return hand

    def gain(self, card: Card):
        self._discard.append(card)

    def discard(self, hand: list[Card]):
        self._discard.extend(hand)

    def victory_points(self, hand: list[Card]) -> int:
        points = 0
        for card in self._discard + self._draw + hand:
            points += {Card.estate: 1, Card.duchy: 3, Card.province: 6}.get(card, 0)
        return points


# --- Strategies ---

class BigMoney(Strategy):
    """Buy the most expensive treasure or province affordable each turn."""

    # Priority order: most expensive first (only treasures and provinces)
    _BUY_ORDER = [
        (8, Card.province),
        (6, Card.gold),
        (3, Card.silver),
    ]

    def play(self, hand, deck, provinces_count, turn, cash):
        for cost, card in self._BUY_ORDER:
            if cash >= cost:
                if card == Card.province and provinces_count <= 0:
                    continue
                return card
        return None


# --- Game loop ---

def game(strategy_a: Strategy, strategy_b: Strategy, start_coppers_a=None, start_coppers_b=None):
    provinces_count = 8
    trash: list[Card] = []

    decks = [Deck.start(), Deck.start()]
    strategies = [strategy_a, strategy_b]
    hands = [
        decks[0].draw(start_coppers_a),
        decks[1].draw(start_coppers_b),
    ]

    turn_counter = 0
    current_player = 0  # 0 for Player A, 1 for Player B

    while True:
        if current_player == 0:
            turn_counter += 1

        deck = decks[current_player]
        hand = hands[current_player]
        strat = strategies[current_player]

        # --- PLAY TURN ---
        ## Trashing logic (Chapel)
        if Card.chapel in hand:
            chapel_idx = hand.index(Card.chapel)
            to_trash = strat.trash(hand, deck, provinces_count, turn_counter)
            for idx in sorted(to_trash, reverse=True):
                if idx != chapel_idx:
                    trash.append(hand.pop(idx))

        ## Calculate Cash
        cash = sum({Card.copper: 1, Card.silver: 2, Card.gold: 3}.get(c, 0) for c in hand)

        ## Buy Phase
        card_gained = strat.play(hand, deck, provinces_count, turn_counter, cash)
        if card_gained:
            if card_gained == Card.province:
                if provinces_count <= 0:
                    raise InvalidAction("No provinces left")
                provinces_count -= 1
            deck.gain(card_gained)

        ## Cleanup and Draw
        deck.discard(hand)
        hands[current_player] = deck.draw()

        # --- CHECK VICTORY ---
        if provinces_count == 0:
            points_a = decks[0].victory_points(hands[0])
            points_b = decks[1].victory_points(hands[1])

            if points_a > points_b:
                return Result.A_WINS, turn_counter, points_a, points_b
            if points_b > points_a:
                return Result.B_WINS, turn_counter, points_b, points_a

            # Tie-breaker: if A just emptied provinces, B still had a turn remaining
            if current_player == 0:
                return Result.B_WINS, turn_counter, points_b, points_a

            return Result.TIE, turn_counter, points_a, points_b

        # --- SWITCH PLAYER ---
        current_player = 1 - current_player


# --- Main ---

if __name__ == "__main__":
    NUM_GAMES = 1000

    results = {Result.A_WINS: 0, Result.B_WINS: 0, Result.TIE: 0}
    total_turns = 0

    for _ in range(NUM_GAMES):
        result, turns, winner_pts, loser_pts = game(BigMoney(), BigMoney())
        results[result] += 1
        total_turns += turns

    avg_turns = total_turns / NUM_GAMES
    print(f"Results over {NUM_GAMES} games (BigMoney vs BigMoney):")
    print(f"  A wins: {results[Result.A_WINS]}  ({results[Result.A_WINS]/NUM_GAMES:.1%})")
    print(f"  B wins: {results[Result.B_WINS]}  ({results[Result.B_WINS]/NUM_GAMES:.1%})")
    print(f"  Ties:   {results[Result.TIE]}  ({results[Result.TIE]/NUM_GAMES:.1%})")
    print(f"  Avg turns: {avg_turns:.1f}")
