import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QVBoxLayout, QHBoxLayout,
    QMessageBox, QRadioButton, QCheckBox, QButtonGroup
)
from TestBlackJack import BlackjackGame
from CameraIntegration import detect_single_card

TEN_VALUES = {"10", "Jack", "Queen", "King"}


# ----------------- Rules Setup Window -----------------
class RulesPopup(QWidget):
    def __init__(self):
        super().__init__()
        self.rules = {
            "dealer_hits_soft_17": True,   # H17 default
            "late_surrender": True,
            "double_after_split": True,
            "resplit_aces": False,
            "hit_split_aces": False
        }
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Set Blackjack Rules")
        layout = QVBoxLayout()

        # Dealer soft 17 rule
        layout.addWidget(QLabel("Dealer Soft 17 Rule:"))
        self.h17_button = QRadioButton("Dealer Hits Soft 17 (H17)")
        self.s17_button = QRadioButton("Dealer Stands on Soft 17 (S17)")
        self.h17_button.setChecked(True)
        group = QButtonGroup(self)
        group.addButton(self.h17_button)
        group.addButton(self.s17_button)
        layout.addWidget(self.h17_button)
        layout.addWidget(self.s17_button)

        # Other rules
        layout.addWidget(QLabel("\nOther Rules:"))
        # Late surrender
        self.surrender_box = QCheckBox("Late Surrender Allowed")
        self.surrender_box.setChecked(True)
        layout.addWidget(self.surrender_box)

        # DAS
        self.das_box = QCheckBox("Double After Split (DAS)")
        self.das_box.setChecked(True)
        layout.addWidget(self.das_box)

        # RSA
        self.rsa_box = QCheckBox("Resplit Aces (RSA)")
        self.rsa_box.setChecked(False)
        layout.addWidget(self.rsa_box)

        # Hit split aces
        self.hit_split_aces_box = QCheckBox("Hit Split Aces Allowed")
        self.hit_split_aces_box.setChecked(False)
        layout.addWidget(self.hit_split_aces_box)

        # Confirm button
        confirm_button = QPushButton("Confirm Rules")
        confirm_button.clicked.connect(self.confirm_rules)
        layout.addWidget(confirm_button)

        self.setLayout(layout)

    def confirm_rules(self):
        # Save rule selections
        self.rules["dealer_hits_soft_17"] = self.h17_button.isChecked()
        self.rules["late_surrender"] = self.surrender_box.isChecked()
        self.rules["double_after_split"] = self.das_box.isChecked()
        self.rules["resplit_aces"] = self.rsa_box.isChecked()
        self.rules["hit_split_aces"] = self.hit_split_aces_box.isChecked()

        # Close popup and launch main UI
        self.close()
        self.main_window = BlackjackUI(self.rules)
        self.main_window.show()


# ----------------- Main Blackjack UI -----------------
class BlackjackUI(QWidget):
    def __init__(self, rules):
        super().__init__()
        self.rules = rules
        self.game = BlackjackGame()
        self.hands_to_play = []
        self.current_hand_index = 0
        self.dealer_hand = []
        self.current_bet = 10
        self.insurance_bet = 0
        self.round_over = False
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Blackjack Game")

        self.main_layout = QVBoxLayout()
        self.button_layout = QHBoxLayout()

        self.balance_label = QLabel(f"Balance: ${self.game.balance}")
        self.bet_label = QLabel(f"Current Bet (per hand): ${self.current_bet}")
        self.rules_label = QLabel(self.format_rules_text())
        self.player_label = QLabel("Player Hands:")
        self.dealer_label = QLabel("Dealer Hand:")

        self.hit_button = QPushButton("Hit")
        self.stand_button = QPushButton("Stand")
        self.double_button = QPushButton("Double Down")
        self.split_button = QPushButton("Split")
        self.surrender_button = QPushButton("Surrender")
        self.increase_bet_button = QPushButton("Increase Bet")
        self.decrease_bet_button = QPushButton("Decrease Bet")
        self.new_round_button = QPushButton("Deal")
        self.exit_button = QPushButton("Exit")

        self.hit_button.clicked.connect(self.hit)
        self.stand_button.clicked.connect(self.stand)
        self.double_button.clicked.connect(self.double_down)
        self.split_button.clicked.connect(self.split)
        self.surrender_button.clicked.connect(self.surrender)
        self.increase_bet_button.clicked.connect(self.increase_bet)
        self.decrease_bet_button.clicked.connect(self.decrease_bet)
        self.new_round_button.clicked.connect(self.new_round)
        self.exit_button.clicked.connect(self.close)

        self.button_layout.addWidget(self.hit_button)
        self.button_layout.addWidget(self.stand_button)
        self.button_layout.addWidget(self.double_button)
        self.button_layout.addWidget(self.split_button)
        self.button_layout.addWidget(self.surrender_button)
        self.button_layout.addWidget(self.new_round_button)
        self.button_layout.addWidget(self.exit_button)

        self.main_layout.addWidget(self.balance_label)
        self.main_layout.addWidget(self.bet_label)
        self.main_layout.addWidget(self.rules_label)

        bet_button_layout = QHBoxLayout()
        bet_button_layout.addWidget(self.decrease_bet_button)
        bet_button_layout.addWidget(self.increase_bet_button)
        self.main_layout.addLayout(bet_button_layout)

        self.main_layout.addWidget(self.player_label)
        self.main_layout.addWidget(self.dealer_label)
        self.main_layout.addLayout(self.button_layout)

        self.setLayout(self.main_layout)

        self.set_play_buttons(False)

    # ---------- format rules text ----------
    def format_rules_text(self):
        lines = []
        lines.append("Rules:")
        lines.append(" • Dealer " + ("Hits" if self.rules["dealer_hits_soft_17"] else "Stands") + " on Soft 17")
        lines.append(" • Late Surrender: " + ("Yes" if self.rules["late_surrender"] else "No"))
        lines.append(" • Double After Split (DAS): " + ("Yes" if self.rules["double_after_split"] else "No"))
        lines.append(" • Resplit Aces (RSA): " + ("Yes" if self.rules["resplit_aces"] else "No"))
        lines.append(" • Hit Split Aces: " + ("Yes" if self.rules["hit_split_aces"] else "No"))
        return "\n".join(lines)

    # ---------- helpers ----------
    def set_play_buttons(self, enabled: bool):
        self.hit_button.setEnabled(enabled)
        self.stand_button.setEnabled(enabled)
        self.double_button.setEnabled(enabled)
        self.split_button.setEnabled(enabled)
        self.surrender_button.setEnabled(enabled if self.rules["late_surrender"] else False)

    def dealer_has_blackjack(self) -> bool:
        return len(self.dealer_hand) == 2 and self.game.calculate_hand(self.dealer_hand) == 21

    def player_has_blackjack(self) -> bool:
        if not self.hands_to_play:
            return False
        hand = self.hands_to_play[0]
        return len(hand) == 2 and self.game.calculate_hand(hand) == 21

    def end_round_immediately(self, messages):
        self.round_over = True
        self.update_labels()
        QMessageBox.information(self, "Round Result", "\n".join(messages))
        self.set_play_buttons(False)
        self.new_round_button.setEnabled(True)
        self.increase_bet_button.setEnabled(True)
        self.decrease_bet_button.setEnabled(True)
        self.hands_to_play = []
        self.dealer_hand = []

    # ---------- UI updates ----------
    def update_labels(self):
        if self.hands_to_play:
            hands_text = []
            for i, hand in enumerate(self.hands_to_play):
                value = self.game.describe_hand(hand)
                cards = ", ".join([f"{rank} of {suit}" for rank, suit, _ in hand])
                if i == self.current_hand_index and not self.round_over:
                    hands_text.append(f"Hand {i+1} ({value}): {cards}   <--- ACTIVE")
                else:
                    hands_text.append(f"Hand {i+1} ({value}): {cards}")
            self.player_label.setText("Player Hands:\n" + "\n".join(hands_text))
        else:
            self.player_label.setText("Player Hands:")

        if self.dealer_hand:
            if not self.round_over:
                first_card = self.dealer_hand[0]
                dealer_text = f"{first_card[0]} of {first_card[1]}, [Hidden]"
                dealer_value = "??"
            else:
                dealer_value = self.game.describe_hand(self.dealer_hand)
                dealer_text = ", ".join([f"{rank} of {suit}" for rank, suit, _ in self.dealer_hand])
            self.dealer_label.setText(f"Dealer Hand ({dealer_value}): {dealer_text}")
        else:
            self.dealer_label.setText("Dealer Hand:")

        self.balance_label.setText(f"Balance: ${self.game.balance}")
        self.bet_label.setText(f"Current Bet (per hand): ${self.current_bet}")

    # ---------- round flow ----------
    def new_round(self):
        if self.hands_to_play and not self.round_over:
            QMessageBox.warning(self, "Invalid Action", "You must finish the current hand first!")
            return

        self.round_over = False
        self.hands_to_play = []
        self.dealer_hand = []
        self.insurance_bet = 0

        if self.game.balance < self.current_bet:
            QMessageBox.information(self, "Game Over", "You don't have enough balance to continue!")
            self.close()
            return

        self.game.balance -= self.current_bet
        self.increase_bet_button.setEnabled(False)
        self.decrease_bet_button.setEnabled(False)
        self.new_round_button.setEnabled(False)
        self.set_play_buttons(True)

        # REPLACE NEXT FOUR LINES WITH THIS
        # ---------- START: Replace initial deal with webcam detection ----------
        # player_hand = []
        # for _ in range(2):
        #     card = detect_single_card()
        #     if card is None:  # fallback to random card if detection fails
        #         card = self.game.deck.pop()
        #     rank, suit = card
        #     value = self.game.card_value(rank)
        #     player_hand.append((rank, suit, value))

        # dealer_hand = []
        # for _ in range(2):
        #     card = detect_single_card()
        #     if card is None:  # fallback to random card
        #         card = self.game.deck.pop()
        #     rank, suit = card
        #     value = self.game.card_value(rank)
        #     dealer_hand.append((rank, suit, value))

        # self.hands_to_play = [player_hand]
        # self.dealer_hand = dealer_hand
        # self.current_hand_index = 0
        # self.update_labels()
        # # ---------- END ----------

        player_hand, self.dealer_hand = self.game.deal_initial_hands()
        self.hands_to_play = [player_hand]
        self.current_hand_index = 0
        self.update_labels()

        upcard_rank = self.dealer_hand[0][0]

        if upcard_rank in TEN_VALUES:
            if self.dealer_has_blackjack():
                msgs = []
                if self.player_has_blackjack():
                    self.game.balance += self.current_bet
                    msgs.append("Dealer has Blackjack. Push (your bet is returned).")
                else:
                    msgs.append("Dealer has Blackjack. You lose.")
                self.end_round_immediately(msgs)
                return

        elif upcard_rank == "Ace":
            insurance_bet = self.current_bet // 2
            reply = QMessageBox.question(
                self,
                "Insurance",
                f"Dealer shows an Ace! Buy Insurance for ${insurance_bet}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                if self.game.balance >= insurance_bet:
                    self.insurance_bet = insurance_bet
                    self.game.balance -= insurance_bet
                    self.update_labels()
                else:
                    QMessageBox.warning(self, "Insufficient Balance", "Not enough to buy insurance.")
                    self.insurance_bet = 0

            if self.dealer_has_blackjack():
                msgs = []
                if self.insurance_bet > 0:
                    payout = self.insurance_bet * 2
                    self.game.balance += payout
                    msgs.append(f"Dealer has Blackjack. Insurance pays ${payout}.")
                else:
                    msgs.append("Dealer has Blackjack.")

                if self.player_has_blackjack():
                    self.game.balance += self.current_bet
                    msgs.append("You also have Blackjack. Push (bet returned).")
                else:
                    msgs.append("You lose the main bet.")

                self.end_round_immediately(msgs)
                return

        if self.player_has_blackjack():
            payout = int(self.current_bet * 2.5)
            self.game.balance += payout
            self.end_round_immediately([f"Blackjack! You win ${payout}."])
            return

    # ---------- player actions ----------
    def hit(self):
        if not self.hands_to_play:
            return
        detected_card = detect_single_card()
        current_hand = self.hands_to_play[self.current_hand_index]
        current_hand.append(detected_card)
        self.update_labels()
        if self.game.calculate_hand(current_hand) > 21:
            self.end_round_immediately([f"Hand {self.current_hand_index+1} busts! Dealer wins."])

    def stand(self):
        self.next_hand_or_end()

    def double_down(self):
        if not self.hands_to_play:
            return
        if self.game.balance >= self.current_bet:
            self.game.balance -= self.current_bet
            self.current_bet *= 2
            detected_card = detect_single_card()   # returns (rank, suit)
            current_hand = self.hands_to_play[self.current_hand_index]
            current_hand.append(detected_card)
            self.update_labels()
            if self.game.calculate_hand(current_hand) > 21:
                self.end_round_immediately([f"Hand {self.current_hand_index+1} busts! Dealer wins."])
                return
            self.next_hand_or_end()
        else:
            QMessageBox.warning(self, "Insufficient Balance", "Cannot double down!")

    def split(self):
        if not self.hands_to_play:
            return
        current_hand = self.hands_to_play[self.current_hand_index]
        if len(current_hand) == 2 and current_hand[0][2] == current_hand[1][2]:
            if self.game.balance >= self.current_bet:
                self.game.balance -= self.current_bet
                QMessageBox.information(
                    self, "Split", 
                    "Please show a card to the camera for the FIRST split hand."
                )
                first_new_card = detect_single_card()
                if first_new_card is None:
                    QMessageBox.warning(self, "No Card Detected", "Please show the card clearly.")
                    return

                QMessageBox.information(
                    self, "Split", 
                    "Now show a card to the camera for the SECOND split hand."
                )
                second_new_card = detect_single_card()
                if second_new_card is None:
                    QMessageBox.warning(self, "No Card Detected", "Please show the card clearly.")
                    return

                # Create the two split hands using the detected cards
                hand1 = [current_hand[0], first_new_card]
                hand2 = [current_hand[1], second_new_card]
                self.hands_to_play[self.current_hand_index] = hand1
                self.hands_to_play.insert(self.current_hand_index + 1, hand2)
                QMessageBox.information(self, "Split", "Hand split! Both hands will be played.")
                self.update_labels()
            else:
                QMessageBox.warning(self, "Insufficient Balance", "Cannot split!")
        else:
            QMessageBox.warning(self, "Cannot Split", "Cards are not the same value!")

    def surrender(self):
        if not self.hands_to_play or self.round_over:
            return
        if not self.rules["late_surrender"]:
            QMessageBox.warning(self, "Not Allowed", "Surrender is not allowed by rules.")
            return
        refund = self.current_bet // 2
        self.game.balance += refund
        self.end_round_immediately([f"You surrendered. Lost half your bet (${refund})."])

    # ---------- bet adjust ----------
    def increase_bet(self):
        if not self.hands_to_play:  # only before a round starts
            if self.current_bet + 10 <= self.game.balance:
                self.current_bet += 10
                self.update_labels()
            else:
                QMessageBox.warning(self, "Invalid Bet", "Not enough balance to increase the bet!")

    def decrease_bet(self):
        if not self.hands_to_play:  # only before a round starts
            if self.current_bet > 10:
                self.current_bet -= 10
                self.update_labels()
            else:
                QMessageBox.warning(self, "Invalid Bet", "Minimum bet is $10!")

    # ---------- dealer finish / settle ----------
    def next_hand_or_end(self):
        self.current_hand_index += 1
        if self.current_hand_index < len(self.hands_to_play):
            self.update_labels()
            return

        dealer_total = self.game.calculate_hand(self.dealer_hand)

        # Dealer must hit until 17; H17 vs S17 rule
        while dealer_total < 17 or (dealer_total == 17 and self.rules["dealer_hits_soft_17"] and self.has_soft_17(self.dealer_hand)):
            QMessageBox.information(
                self, 
                "Dealer Hit", 
                "Dealer must draw another card. Please show the next dealer card to the camera."
            )
            detected_card = detect_single_card()

            if detected_card is None:
                QMessageBox.warning(self, "No Card Detected", "Please show the dealer's card clearly.")
                break

            # Add the detected card to the dealer's hand
            self.dealer_hand.append(detected_card)
            dealer_total = self.game.calculate_hand(self.dealer_hand)
            self.update_labels()

        if self.hands_to_play:
            self.current_hand_index = len(self.hands_to_play) - 1

        self.update_labels()
        self.calculate_results()

    def has_soft_17(self, hand):
        total = self.game.calculate_hand(hand)
        if total != 17:
            return False
        values = [card[2] for card in hand]
        return 11 in values and sum(values) > total

    def calculate_results(self):
        dealer_value = self.game.calculate_hand(self.dealer_hand)
        messages = []

        if self.insurance_bet > 0:
            if len(self.dealer_hand) == 2 and dealer_value == 21:
                payout = self.insurance_bet * 2
                self.game.balance += payout
                messages.append(f"Insurance pays ${payout}!")
            else:
                messages.append("Insurance lost.")

        for i, hand in enumerate(self.hands_to_play):
            player_value = self.game.calculate_hand(hand)
            if len(hand) == 2 and player_value == 21:
                payout = int(self.current_bet * 2.5)
                self.game.balance += payout
                messages.append(f"Hand {i+1}: Blackjack! Win ${payout}.")
            elif player_value > 21:
                messages.append(f"Hand {i+1}: Bust. Dealer wins.")
            elif dealer_value > 21:
                self.game.balance += self.current_bet * 2
                messages.append(f"Hand {i+1}: Dealer busts! Win ${self.current_bet * 2}.")
            elif player_value > dealer_value:
                self.game.balance += self.current_bet * 2
                messages.append(f"Hand {i+1}: You win ${self.current_bet * 2}.")
            elif player_value < dealer_value:
                messages.append(f"Hand {i+1}: Dealer wins.")
            else:
                self.game.balance += self.current_bet
                messages.append(f"Hand {i+1}: Push. Bet returned.")

        self.round_over = True
        self.update_labels()
        QMessageBox.information(self, "Round Result", "\n".join(messages))
        self.set_play_buttons(False)
        self.new_round_button.setEnabled(True)
        self.increase_bet_button.setEnabled(True)
        self.decrease_bet_button.setEnabled(True)
        self.hands_to_play = []
        self.dealer_hand = []


if __name__ == "__main__":
    app = QApplication(sys.argv)
    rules_popup = RulesPopup()
    rules_popup.show()
    sys.exit(app.exec())
