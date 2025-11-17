import cv2

def calculate_hand(hand):
    value = sum(card[2] for card in hand)
    aces = sum(1 for card in hand if card[0] == 'Ace')
    # Adjust Ace values if needed
    while value > 21 and aces:
        # Treat Ace as 1 instead of 11
        value -= 10
        aces -= 1
    return value

def display_hand(name, hand, reveal_all=True):
    if not reveal_all:
        print(f"{name}'s Hand: [{hand[0][0]} of {hand[0][1]}] and [Hidden]")
    else:
        cards = ", ".join([f"{rank} of {suit}" for rank, suit, _ in hand])
        print(f"{name}'s Hand: {cards} (Value: {calculate_hand(hand)})")
        
def capture_card_image():
    # The camera must capture the rank, suit, and value of each card
    # The next card is only dealt when the previous card has been detected and processed
    
    return None

# Main Function to play Blackjack
def blackjack():
    
    # Randomly deals two cards to the player and the dealer
        # The first card dealt in the game is for the player
        # The second card dealt in the game is for the dealer
        # The third card dealt in the game is for the player
        # The fourth card dealt in the game is for the dealer and is hidden
    player_hand = [capture_card_image(), capture_card_image()]
    dealer_hand = [capture_card_image(), capture_card_image()]

    display_hand("Player", player_hand)
    display_hand("Dealer", dealer_hand, reveal_all=False)

    # Player's turn
    while calculate_hand(player_hand) < 21:
        move = input("Do you want to [H]it or [S]tand? ").strip().lower()
        if move == 'h':
            # Call the capture_card_image() function here to get the next card
            player_hand.append(capture_card_image())
            display_hand("Player", player_hand)
            if calculate_hand(player_hand) > 21:
                print("Player busts! Dealer wins.\n\n")
                return
        elif move == 's':
            break

    # Dealer's turn
    display_hand("Dealer", dealer_hand, reveal_all=True)
    while calculate_hand(dealer_hand) < 17:
        # Call the capture_card_image() function here to get the next card
        dealer_hand.append(capture_card_image())
        display_hand("Dealer", dealer_hand, reveal_all=True)

    # Final results
    player_value = calculate_hand(player_hand)
    dealer_value = calculate_hand(dealer_hand)

    if dealer_value > 21:
        print("Dealer busts! Player wins.\n\n")
    elif player_value > dealer_value:
        print("Player wins!\n\n")
    elif player_value < dealer_value:
        print("Dealer wins!\n\n")
    else:
        print("It's a tie!\n\n")

# Run the game infinitely
if __name__ == "__main__":
    while True:
        blackjack()

# Notes:
    # We should have an option in the game to double check that the card detected is correct
        # If not, we should have an option to retake the picture of the card
        # We should have an option to quit the game as well
    