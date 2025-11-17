import random

# Global Variables
suits = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
ranks = {
    'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5, 'Six': 6,
    'Seven': 7, 'Eight': 8, 'Nine': 9, 'Ten': 10,
    'Jack': 10, 'Queen': 10, 'King': 10, 'Ace': 11
}
starting_balance = 100
bet_amount = 10

# Main Logic Class
class BlackjackGame:
    def __init__(self):
        self.balance = starting_balance
        self.deck = self.create_deck()
        self.discard_pile = []  # Keeps track of used cards

    # Create deck for game
    def create_deck(self):
        deck = []
        for _ in range(2):  # Two decks combined for testing
            for suit in suits:
                for rank, value in ranks.items():
                    deck.append((rank, suit, value))
        random.shuffle(deck)
        return deck

    # Calculate hand value with Ace adjustment
    def calculate_hand(self, hand):
        value = sum(card[2] for card in hand)
        aces = sum(1 for card in hand if card[0] == 'Ace')
        while value > 21 and aces:
            value -= 10
            aces -= 1
        return value

    # Describe hand as Soft/Hard
    def describe_hand(self, hand):
        value = self.calculate_hand(hand)
        if any(card[0] == "Ace" for card in hand):
            raw_value = sum(ranks[card[0]] for card in hand)
            if raw_value <= 21:
                return f"Soft {value}"
        return f"Hard {value}"

    # Display current hand
    def display_hand(self, name, hand, reveal_all=True):
        if not reveal_all:
            print(f"{name}'s Hand: [{hand[0][0]} of {hand[0][1]}] and [Hidden]")
        else:
            cards = ", ".join([f"{rank} of {suit}" for rank, suit, _ in hand])
            print(f"{name}'s Hand: {cards} (Value: {self.describe_hand(hand)})")

    # Deal initial hands (can be replaced with webcam qCard)
    def deal_initial_hands(self, player_cards=None, dealer_cards=None):
        """
        player_cards and dealer_cards should be lists of tuples:
        [(rank, suit, value), ...]
        """
        if len(self.deck) <= 26:
            self.shuffle_discard_back()

        # Use webcam cards if provided, else pop from deck
        if player_cards is None:
            player_hand = [self.deck.pop(), self.deck.pop()]
        else:
            player_hand = player_cards

        if dealer_cards is None:
            dealer_hand = [self.deck.pop(), self.deck.pop()]
        else:
            dealer_hand = dealer_cards

        return player_hand, dealer_hand

    # Add discard pile back to deck and shuffle
    def shuffle_discard_back(self):
        print("\n*** Shuffling discard pile back into deck ***")
        self.deck.extend(self.discard_pile)
        random.shuffle(self.deck)
        self.discard_pile.clear()

    # Append card from webcam to hand
    def append_card(self, hand, qCard):
        """
        qCard should be a tuple: (rank, suit, value)
        """
        hand.append(qCard)
        return hand

    # Player turn logic (can be adapted to use webcam instead of deck pop)
    def player_turn(self, hand):
        hands_to_play = [hand]
        final_hands = []
        bets = []

        while hands_to_play:
            current_hand = hands_to_play.pop(0)
            current_bet = bet_amount
            first_action = True

            # Split logic
            if len(current_hand) == 2 and current_hand[0][2] == current_hand[1][2] and self.balance >= bet_amount:
                choice = input(f"You can split {current_hand[0][0]}s. Split? (y/n): ").strip().lower()
                if choice == 'y':
                    self.balance -= bet_amount
                    hand1 = [current_hand[0], self.deck.pop()]
                    hand2 = [current_hand[1], self.deck.pop()]
                    hands_to_play.insert(0, hand2)
                    current_hand = hand1

            while self.calculate_hand(current_hand) < 21:
                if first_action:
                    move = input("Do you want to [H]it, [S]tand, [D]ouble Down: ").strip().lower()
                else:
                    move = input("Do you want to [H]it or [S]tand: ").strip().lower()

                if move == 'h':
                    current_hand.append(self.deck.pop())
                    self.display_hand("Player", current_hand)
                    if self.calculate_hand(current_hand) > 21:
                        print("Player busts this hand!")
                        break
                elif move == 's':
                    break
                elif move == 'd' and first_action and self.balance >= current_bet:
                    self.balance -= current_bet
                    current_bet *= 2
                    print("Player doubles down! One final card...")
                    current_hand.append(self.deck.pop())
                    self.display_hand("Player", current_hand)
                    break
                else:
                    print("Invalid input. Please try again.")

                first_action = False

            final_hands.append(current_hand)
            bets.append(current_bet)

        self.discard_pile.extend(final_hands)
        return final_hands, bets

    # Dealer turn logic
    def play_dealer_hand(self, dealer_hand):
        self.display_hand("Dealer", dealer_hand, reveal_all=True)
        while self.calculate_hand(dealer_hand) < 17:
            dealer_hand.append(self.deck.pop())
            self.display_hand("Dealer", dealer_hand, reveal_all=True)
        self.discard_pile.extend(dealer_hand)
        return dealer_hand

    # Settle player hands against dealer
    def settle_hands(self, player_hands, bets, dealer_hand, insurance_bet=0):
        dealer_value = self.calculate_hand(dealer_hand)
        if dealer_value == 21 and len(dealer_hand) == 2 and insurance_bet > 0:
            print("Dealer has Blackjack! Insurance pays 2:1.")
            self.balance += insurance_bet * 3

        for idx, hand in enumerate(player_hands):
            player_value = self.calculate_hand(hand)
            current_bet = bets[idx]

            print(f"\nResult for Player Hand {idx+1} (Bet ${current_bet}):")
            if len(hand) == 2 and player_value == 21:
                print("Blackjack! Pays 3:2.")
                self.balance += current_bet * 2.5
            elif player_value > 21:
                print("Bust! Dealer wins this hand.")
            elif dealer_value > 21:
                print(f"Dealer busts! Player wins ${current_bet}.")
                self.balance += current_bet * 2
            elif player_value > dealer_value:
                print(f"Player wins ${current_bet}.")
                self.balance += current_bet * 2
            elif player_value < dealer_value:
                print("Dealer wins this hand.")
            else:
                print("Push! Bet returned.")
                self.balance += current_bet
