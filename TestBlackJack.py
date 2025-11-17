import random

# --- Constants ---
SUITS = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
RANKS = {
    'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5, 'Six': 6,
    'Seven': 7, 'Eight': 8, 'Nine': 9, 'Ten': 10,
    'Jack': 10, 'Queen': 10, 'King': 10, 'Ace': 11
}
INITIAL_BALANCE = 100
BET_AMOUNT = 10


# --- Deck Handling ---
def create_deck():
    deck = []
    for _ in range(2):  # two decks combined
        for suit in SUITS:
            for rank, value in RANKS.items():
                deck.append((rank, suit, value))
    random.shuffle(deck)
    return deck


def calculate_hand(hand):
    value = sum(card[2] for card in hand)
    aces = sum(1 for card in hand if card[0] == 'Ace')
    while value > 21 and aces:
        value -= 10
        aces -= 1
    return value


def describe_hand(hand):
    value = calculate_hand(hand)
    if any(card[0] == "Ace" for card in hand):
        raw_value = sum(RANKS[card[0]] for card in hand)
        if raw_value <= 21:
            return f"Soft {value}"
    return f"Hard {value}"


def display_hand(name, hand, reveal_all=True):
    if not reveal_all:
        print(f"{name}'s Hand: [{hand[0][0]} of {hand[0][1]}] and [Hidden]")
    else:
        cards = ", ".join([f"{rank} of {suit}" for rank, suit, _ in hand])
        print(f"{name}'s Hand: {cards} (Value: {describe_hand(hand)})")


# --- Player Turn ---
def player_turn(deck, hand, balance, discard_pile):
    hands_to_play = [hand]
    final_hands = []
    bets = []

    while hands_to_play:
        current_hand = hands_to_play.pop(0)
        current_bet = BET_AMOUNT
        first_action = True
        hand_done = False   # <-- flag to track if the hand is finished


        # Offer Split
        if len(current_hand) == 2 and current_hand[0][2] == current_hand[1][2] and balance >= BET_AMOUNT:
            choice = input(f"You can split {current_hand[0][0]}s. Split? (y/n): ").strip().lower()
            if choice == 'y':
                print("Splitting hand...")
                balance -= BET_AMOUNT
                # Split into two separate hands
                hand1 = [current_hand[0], deck.pop()]
                hand2 = [current_hand[1], deck.pop()]
                hands_to_play.insert(0, hand2)
                current_hand = hand1

        # Player decision loop
        while calculate_hand(current_hand) < 21 and not hand_done:
            if first_action:
                move = input("Do you want to [H]it, [S]tand, [D]ouble Down, Su[R]render: ").strip().lower()
                while move not in ['h', 's', 'd', 'r']:
                    print("Invalid input. Please try again.")
                    move = input("Do you want to [H]it, [S]tand, [D]ouble Down, Su[R]render: ").strip().lower()
            else:
                move = input("Do you want to [H]it or [S]tand: ").strip().lower()
                while move not in ['h', 's']:
                    print("Invalid input. Please try again.")
                    move = input("Do you want to [H]it or [S]tand: ").strip().lower()

            # --- handle valid move ---
            if move == 'h':
                current_hand.append(deck.pop())
                display_hand("Player", current_hand)
                if calculate_hand(current_hand) > 21:
                    print("Player busts this hand!")
                    hand_done = True
                first_action = False

            elif move == 's':
                hand_done = True
                break

            elif move == 'd' and first_action and balance >= current_bet:
                balance -= current_bet
                current_bet *= 2
                print("Player doubles down! One final card...")
                current_hand.append(deck.pop())
                display_hand("Player", current_hand)
                hand_done = True
                break

            elif move == 'r' and first_action:
                print("Player surrenders. Half the bet is lost.")
                refund = current_bet / 2
                balance += refund
                return [[]], [0], balance
                break


        # add hand after loop ends
        final_hands.append(current_hand)
        bets.append(current_bet)


    discard_pile.extend(final_hands)
    return final_hands, bets, balance


# --- Dealer Turn ---
def dealer_turn(deck, dealer_hand, discard_pile):
    display_hand("Dealer", dealer_hand, reveal_all=True)
    while calculate_hand(dealer_hand) < 17:
        dealer_hand.append(deck.pop())
        display_hand("Dealer", dealer_hand, reveal_all=True)
    discard_pile.extend(dealer_hand)
    return dealer_hand


# --- Main Game ---
def blackjack():
    balance = INITIAL_BALANCE
    deck = create_deck()
    discard_pile = []

    while balance >= BET_AMOUNT:
        print("\n--- New Hand ---")
        print(f"Current Balance: ${balance}")

        # Re-shuffle when deck gets low
        if len(deck) <= 26:
            print("\n*** Shuffling discard pile back into deck ***")
            deck.extend(discard_pile)
            random.shuffle(deck)
            discard_pile.clear()

        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]

        # Deduct base bet at the start of every hand
        balance -= BET_AMOUNT
        current_bet = BET_AMOUNT

        display_hand("Player", player_hand)
        display_hand("Dealer", dealer_hand, reveal_all=False)

        # --- Check for player blackjack immediately ---
        if calculate_hand(player_hand) == 21:
            print("Player has Blackjack! Pays 3:2.")
            balance += int(BET_AMOUNT * 2.5)
            continue

        # --- Insurance + Dealer Blackjack Check ---
        insurance_bet = 0
        if dealer_hand[0][0] == "Ace" and balance >= 5:
            choice = input("Dealer shows an Ace! Do you want Insurance for $5? (y/n): ").strip().lower()
            if choice == "y":
                insurance_bet = 5
                balance -= insurance_bet
                print("Insurance bet placed.")

        dealer_shows_10_value = dealer_hand[0][2] == 10
        dealer_checks_blackjack = dealer_hand[0][0] == "Ace" or dealer_shows_10_value

        if dealer_checks_blackjack:
            print("Dealer checks for Blackjack...")
            if calculate_hand(dealer_hand) == 21:
                display_hand("Dealer", dealer_hand, reveal_all=True)
                if insurance_bet > 0:
                    print("Dealer has Blackjack! Insurance pays 2:1.")
                    balance += insurance_bet * 3
                print("Dealer has Blackjack! Dealer wins this round.")
                continue
            elif insurance_bet > 0:
                print("Dealer does not have Blackjack. Insurance bet lost.")

        # --- Player Turn ---
        player_hands, bets, balance = player_turn(deck, player_hand, balance, discard_pile)

        # --- Dealer Turn ---
        dealer_hand = dealer_turn(deck, dealer_hand, discard_pile)
        dealer_value = calculate_hand(dealer_hand)

        # --- Results ---
        for idx, hand in enumerate(player_hands):
                # Handle surrendered hands
            if bets[idx] == 0 and hand == []:
                print(f"\nResult for Player Hand {idx+1}: Surrendered (lost half bet).")
                continue

            player_value = calculate_hand(hand)
            current_bet = bets[idx]

            print(f"\nResult for Player Hand {idx+1} (Bet ${current_bet}):")
            if len(hand) == 2 and calculate_hand(hand) == 21:
                print("Blackjack! Pays 3:2.")
                balance += current_bet * 2.5
            elif player_value > 21:
                print("Bust! Dealer wins this hand.")
            elif dealer_value > 21:
                print(f"Dealer busts! Player wins ${current_bet}.")
                balance += current_bet * 2
            elif player_value > dealer_value:
                print(f"Player wins ${current_bet}.")
                balance += current_bet * 2
            elif player_value < dealer_value:
                print("Dealer wins this hand.")
            else:
                print("Push! Bet returned.")
                balance += current_bet

        # --- Round End ---
        if balance < BET_AMOUNT:
            print("\nYou don’t have enough money to continue. Game over!")
            break
        else:
            print(f"\nEnd of round balance: ${balance}")


        cont = input("Play another hand? (y/n): ").strip().lower()
        if cont != 'y':
            print(f"Ending game. Final balance: ${balance}")
            break


# --- Run the Game ---
if __name__ == "__main__":
    blackjack()
