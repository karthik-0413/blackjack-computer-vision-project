import random

print(">>> Loaded TestBlackJack from:", __file__)

class BlackjackGame:
    def __init__(self, num_decks=6):
        self.num_decks = num_decks
        self.balance = 1000
        self.deck = self.create_deck(num_decks)
        random.shuffle(self.deck)

    def create_deck(self, num_decks=6):
        ranks = ["Two", "Three", "Four", "Five", "Six", "Seven", "Eight",
                 "Nine", "Ten", "Jack", "Queen", "King", "Ace"]
        suits = ["Hearts", "Diamonds", "Clubs", "Spades"]

        deck = []
        for _ in range(num_decks):
            for suit in suits:
                for rank in ranks:
                    if rank in ["Ten", "Jack", "Queen", "King"]:
                        value = 10
                    elif rank == "Ace":
                        value = 11
                    else:
                        # Two = 2, Three = 3, ..., Nine = 9
                        value = ["Two", "Three", "Four", "Five", "Six",
                                 "Seven", "Eight", "Nine"].index(rank) + 2
                    deck.append((rank, suit, value))
        return deck

    def deal_initial_hands(self):
        # Deal two cards to player and dealer
        player_hand = [self.deck.pop(), self.deck.pop()]
        dealer_hand = [self.deck.pop(), self.deck.pop()]
        return player_hand, dealer_hand

    def calculate_hand(self, hand):
        total = sum(card[2] for card in hand)
        aces = sum(1 for card in hand if card[0] == "Ace")
        # Adjust Aces from 11 → 1 if needed
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    def describe_hand(self, hand):
        total = self.calculate_hand(hand)
        return str(total)
    
    def card_value(self, rank):
        """Return blackjack value for a given rank"""
        if rank in ["Ten", "Jack", "Queen", "King"]:
            return 10
        elif rank == "Ace":
            return 11
        else:
            rank_map = {
                "Two": 2, "Three": 3, "Four": 4, "Five": 5,
                "Six": 6, "Seven": 7, "Eight": 8, "Nine": 9
            }
            return rank_map.get(rank, 0)