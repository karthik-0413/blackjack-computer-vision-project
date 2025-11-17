import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QVBoxLayout, QHBoxLayout,
    QMessageBox, QRadioButton, QCheckBox, QButtonGroup
)
from TestBlackJack import BlackjackGame
from CameraIntegration import detect_single_card, obtain_card_value

from basic_strategy import get_basic_advice

from PyQt6.QtWidgets import QComboBox 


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

        # Number of decks
        layout.addWidget(QLabel("Number of Decks:"))
        self.deck_count_box = QComboBox()
        self.deck_count_box.addItems(["1", "2", "4", "6", "8"])
        self.deck_count_box.setCurrentText("6")  # default casino shoe
        layout.addWidget(self.deck_count_box)

        # ---------- NEW: Bankroll & betting config ----------
        layout.addWidget(QLabel("Minimum Bet:"))
        self.min_bet_box = QComboBox()
        self.min_bet_box.addItems(["5", "10", "25", "50", "100"])
        self.min_bet_box.setCurrentText("10")
        layout.addWidget(self.min_bet_box)

        layout.addWidget(QLabel("Bet Spread (max multiple of min bet):"))
        self.bet_spread_box = QComboBox()
        self.bet_spread_box.addItems(["1", "2", "4", "6", "8", "10", "12"])
        self.bet_spread_box.setCurrentText("10")
        layout.addWidget(self.bet_spread_box)

        layout.addWidget(QLabel("Starting Balance:"))
        self.starting_balance_box = QComboBox()
        self.starting_balance_box.addItems(["500", "1000", "2000", "5000", "10000"])
        self.starting_balance_box.setCurrentText("1000")
        layout.addWidget(self.starting_balance_box)
        # ---------- END NEW ----------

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
        self.rules["num_decks"] = int(self.deck_count_box.currentText())

        # ---------- NEW: Save bankroll & betting config ----------
        self.rules["min_bet"] = int(self.min_bet_box.currentText())
        self.rules["bet_spread"] = int(self.bet_spread_box.currentText())
        self.rules["starting_balance"] = int(self.starting_balance_box.currentText())
        # ---------- END NEW ----------

        # Close popup and launch main UI
        self.close()
        self.main_window = BlackjackUI(self.rules)
        self.main_window.show()


# ----------------- Main Blackjack UI -----------------
class BlackjackUI(QWidget):
    def __init__(self, rules):
        super().__init__()
        self.rules = rules
        self.game = BlackjackGame(num_decks=self.rules.get("num_decks", 6))
        self.hands_to_play = []
        self.current_hand_index = 0
        self.dealer_hand = []
        self.current_bet = 10
        self.insurance_bet = 0
        self.round_over = False
        self.running_count = 0
        self.true_count = 0.0
        self.num_decks = self.rules.get("num_decks", 6)

        # ---------- NEW: Initialize bankroll & betting controls ----------
        self.min_bet = self.rules.get("min_bet", 10)
        self.bet_spread = self.rules.get("bet_spread", 10)
        self.current_bet = self.min_bet  # current bet tracks in steps of min_bet
        self.game.balance = self.rules.get("starting_balance", 1000)
        # ---------- END NEW ----------

        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Blackjack Game")

        self.main_layout = QVBoxLayout()
        self.button_layout = QHBoxLayout()

        self.balance_label = QLabel(f"Balance: ${self.game.balance}")
        self.bet_label = QLabel(f"Current Bet (per hand): ${self.current_bet}")
        self.rules_label = QLabel(self.format_rules_text())
        self.running_count_label = QLabel("Running Count: 0")
        self.true_count_label = QLabel("True Count: 0.0")
        self.player_label = QLabel("Player Hands:")
        self.dealer_label = QLabel("Dealer Hand:")
        self.advice_label = QLabel("Advice:")

        # ---------- NEW: Suggested bet label ----------
        self.suggested_bet_label = QLabel("Suggested Bet: $0")
        # ---------- END NEW ----------

        self.hit_button = QPushButton("Hit")
        self.stand_button = QPushButton("Stand")
        self.double_button = QPushButton("Double Down")
        self.split_button = QPushButton("Split")
        self.surrender_button = QPushButton("Surrender")
        self.increase_bet_button = QPushButton("Increase Bet")
        self.decrease_bet_button = QPushButton("Decrease Bet")
        self.new_round_button = QPushButton("Deal")
        self.exit_button = QPushButton("Exit")
        self.reshuffle_button = QPushButton("Reshuffle Shoe")


        self.hit_button.clicked.connect(self.hit)
        self.stand_button.clicked.connect(self.stand)
        self.double_button.clicked.connect(self.double_down)
        self.split_button.clicked.connect(self.split)
        self.surrender_button.clicked.connect(self.surrender)
        self.increase_bet_button.clicked.connect(self.increase_bet)
        self.decrease_bet_button.clicked.connect(self.decrease_bet)
        self.new_round_button.clicked.connect(self.new_round)
        self.exit_button.clicked.connect(self.close)
        self.reshuffle_button.clicked.connect(self.reshuffle_shoe)


        self.button_layout.addWidget(self.hit_button)
        self.button_layout.addWidget(self.stand_button)
        self.button_layout.addWidget(self.double_button)
        self.button_layout.addWidget(self.split_button)
        self.button_layout.addWidget(self.surrender_button)
        self.button_layout.addWidget(self.new_round_button)
        self.button_layout.addWidget(self.exit_button)
        self.button_layout.addWidget(self.reshuffle_button)


        self.main_layout.addWidget(self.balance_label)
        self.main_layout.addWidget(self.bet_label)
        self.main_layout.addWidget(self.rules_label)
        self.main_layout.addWidget(self.running_count_label)
        self.main_layout.addWidget(self.true_count_label)
        # ---------- NEW: show suggested bet ----------
        self.main_layout.addWidget(self.suggested_bet_label)
        # ---------- END NEW ----------

        bet_button_layout = QHBoxLayout()
        bet_button_layout.addWidget(self.decrease_bet_button)
        bet_button_layout.addWidget(self.increase_bet_button)
        self.main_layout.addLayout(bet_button_layout)

        self.main_layout.addWidget(self.player_label)
        self.main_layout.addWidget(self.dealer_label)
        self.main_layout.addWidget(self.advice_label)
        self.main_layout.addLayout(self.button_layout)

        self.insurance_advice_label = QLabel("Insurance Advice:")
        self.main_layout.addWidget(self.insurance_advice_label)
        self.main_layout.addWidget(self.advice_label)


        self.setLayout(self.main_layout)

        self.set_play_buttons(False)

        # ---------- NEW: initialize suggested bet display ----------
        self.update_suggested_bet()
        # ---------- END NEW ----------

    # ---------- counting methods ----------
    def update_running_count(self, card):
        """Hi-Lo counting system"""
        rank = card[0]
        if rank in {"Two","Three","Four","Five","Six"}:
            self.running_count += 1
        elif rank in {"10","Jack","Queen","King","Ace"}:
            self.running_count -= 1
        # 7–9 → 0, do nothing

        # Update true count (0.5 steps)
        decks_remaining = max(1, len(self.game.deck) / 52)
        self.true_count = round((self.running_count / decks_remaining) * 2) / 2

        # ---------- NEW: keep suggested bet in sync with count ----------
        self.update_suggested_bet()
        # ---------- END NEW ----------


    # ---------- format rules text ----------
    def format_rules_text(self):
        lines = []
        lines.append("Rules:")
        lines.append(" • Dealer " + ("Hits" if self.rules["dealer_hits_soft_17"] else "Stands") + " on Soft 17")
        lines.append(" • Late Surrender: " + ("Yes" if self.rules["late_surrender"] else "No"))
        lines.append(" • Double After Split (DAS): " + ("Yes" if self.rules["double_after_split"] else "No"))
        lines.append(" • Resplit Aces (RSA): " + ("Yes" if self.rules["resplit_aces"] else "No"))
        lines.append(" • Hit Split Aces: " + ("Yes" if self.rules["hit_split_aces"] else "No"))
        # ---------- NEW: show table min / spread / starting bankroll ----------
        lines.append(f" • Minimum Bet: ${self.min_bet}")
        lines.append(f" • Bet Spread: 1–{self.bet_spread}×")
        lines.append(f" • Starting Balance: ${self.game.balance}")
        # ---------- END NEW ----------
        return "\n".join(lines)

    # ---------- helpers ----------
    def set_play_buttons(self, enabled: bool):
        self.hit_button.setEnabled(enabled)
        self.stand_button.setEnabled(enabled)
        self.double_button.setEnabled(enabled)
        self.split_button.setEnabled(enabled)
        self.surrender_button.setEnabled(enabled if self.rules["late_surrender"] else False)
        self.reshuffle_button.setEnabled(not enabled)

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

        self.running_count_label.setText(f"Running Count: {self.running_count}")
        self.true_count_label.setText(f"True Count: {self.true_count:+.1f}")

        # ---------- NEW: refresh suggested bet every UI update ----------
        self.update_suggested_bet()
        # ---------- END NEW ----------

        self.update_advice()


    # ---------- round flow ----------
    def new_round(self):
        if self.hands_to_play and not self.round_over:
            QMessageBox.warning(self, "Invalid Action", "You must finish the current hand first!")
            return

        self._insurance_resolved = False
        self.round_over = False
        self.hands_to_play = []
        self.dealer_hand = []
        self.insurance_bet = 0

        self.current_bet = self.compute_suggested_bet()
        self.update_labels()

        if self.game.balance < self.current_bet:
            QMessageBox.information(self, "Game Over", "You don't have enough balance to continue!")
            self.close()
            return

        self.game.balance -= self.current_bet
        self.increase_bet_button.setEnabled(False)
        self.decrease_bet_button.setEnabled(False)
        self.new_round_button.setEnabled(False)
        self.set_play_buttons(True)


        player_hand = []
        for _ in range(2):
            card = obtain_card_value()  # How to make it 
            rank = card[0]
            suit = card[1]
            value = self.game.card_value(rank)
            player_hand.append((rank, suit, value))

        dealer_hand = []
        for _ in range(2):
            card = obtain_card_value()
            rank = card[0]
            suit = card[1]
            value = self.game.card_value(rank)
            dealer_hand.append((rank, suit, value))
        
        # player_hand, self.dealer_hand = self.game.deal_initial_hands()
            
            
        for card in player_hand + self.dealer_hand:
            self.update_running_count(card)
        self.hands_to_play = [player_hand]
        self.hand_bets = [self.current_bet]
        self.current_hand_index = 0
        self.update_labels()
        self.update_advice()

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
            from basic_strategy import get_insurance_advice
            advice = get_insurance_advice(self.true_count)
            self.insurance_advice_label.setText(f"Insurance Advice: {advice}")
            reply = QMessageBox.question(
                self,
                "Insurance",
                f"Dealer shows an Ace! Buy Insurance for ${insurance_bet}?\n\n"
                f"Advice: {advice} (TC {self.true_count:+.1f})",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                if self.game.balance >= insurance_bet:
                    self.insurance_bet = insurance_bet
                    self.game.balance -= insurance_bet
                    self._insurance_resolved = True
                    self.update_labels()
                else:
                    QMessageBox.warning(self, "Insufficient Balance", "Not enough to buy insurance.")
                    self.insurance_bet = 0
                    self._insurance_resolved = True
                    self.update_labels()
                    self.update_advice()
            else:
                # Player declined insurance
                self._insurance_resolved = True   # mark resolved here too
                self.update_labels()
                self.update_advice()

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
            else:
                # Dealer checks and does not have Blackjack
                if self.insurance_bet > 0:
                    QMessageBox.information(self, "Insurance", "Dealer checked: No Blackjack. Insurance bet lost.")
                    self.insurance_bet = 0
                else:
                    QMessageBox.information(self, "Insurance", "Dealer checked: No Blackjack.")
                self._insurance_resolved = True
                self.update_labels()
                self.update_advice()
            self.insurance_advice_label.setText("Insurance Advice:")


        if self.player_has_blackjack():
            payout = int(self.current_bet * 2.5)
            self.game.balance += payout
            self.end_round_immediately([f"Blackjack! You win ${payout}."])
            return
    
    def update_advice(self):
        if not self.hands_to_play or self.round_over:
            self.advice_label.setText("Advice:")
            return

        dealer_upcard_rank = self.dealer_hand[0][0] if self.dealer_hand else None
        if not dealer_upcard_rank:
            self.advice_label.setText("Advice:")
            return

        hand = self.hands_to_play[self.current_hand_index]
        is_first = (len(hand) == 2)

        can_split_now = (
            len(hand) == 2
            and hand[0][2] == hand[1][2]
            and self.game.balance >= self.current_bet
        )

        can_double_now = (
            is_first
            and self.game.balance >= self.current_bet
            and (
                self.rules["double_after_split"]
                or self.current_hand_index == 0
                or len(self.hands_to_play) == 1
            )
        )

        advice = get_basic_advice(
            hand,
            dealer_upcard_rank,
            self.rules,
            is_first_action=is_first,
            can_split_now=can_split_now,
            can_double_now=can_double_now,
            true_count=self.true_count,
        )

        self.advice_label.setText(f"Advice: {advice}")


    # ---------- player actions ----------
    def hit(self):
        if not self.hands_to_play:
            return
        detected_card = detect_single_card()
        current_hand = self.hands_to_play[self.current_hand_index]
        current_hand.append(self.game.deck.pop())                   # NEED TO UPDATE THIS
        self.update_running_count(current_hand[-1])
        self.update_labels()
        self.update_advice()
        if self.game.calculate_hand(current_hand) > 21:
            self.end_round_immediately([f"Hand {self.current_hand_index+1} busts! Dealer wins."])
        elif self.game.calculate_hand(current_hand) == 21:
            self.next_hand_or_end()

    def stand(self):
        self.next_hand_or_end()

    def double_down(self):
        if not self.hands_to_play:
            return
        if self.game.balance >= self.current_bet:
            self.game.balance -= self.current_bet
            self.hand_bets[self.current_hand_index] += self.current_bet
            current_hand = self.hands_to_play[self.current_hand_index]
            current_hand.append(self.game.deck.pop())                   # NEED TO UPDATE THIS
            self.update_running_count(current_hand[-1])
            self.update_labels()
            self.update_advice()
            if self.game.calculate_hand(current_hand) > 21:
                self.end_round_immediately([f"Hand {self.current_hand_index+1} busts! Dealer wins."])
                return
            elif self.game.calculate_hand(current_hand) == 21:
                self.stand()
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
                self.hand_bets[self.current_hand_index] = self.current_bet
                self.hand_bets.insert(self.current_hand_index + 1, self.current_bet)
                for new_card in [hand1[-1], hand2[-1]]:
                    self.update_running_count(new_card)
                QMessageBox.information(self, "Split", "Hand split! Both hands will be played.")
                self.update_labels()
                self.update_advice()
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

    def reshuffle_shoe(self):
        # Only allow reshuffle between rounds (safer & avoids weird edge cases)
        if self.hands_to_play and not self.round_over:
            QMessageBox.warning(self, "Finish Hand", "You can reshuffle only between rounds.")
            return

        # Rebuild just the shoe; do NOT re-init the whole game (preserves balance, etc.)
        if hasattr(self.game, "build_deck"):
            self.game.build_deck(self.num_decks)   # your BlackjackGame likely shuffles here
        else:
            # Fallback if build_deck doesn't exist: re-create the game but preserve balance.
            prev_balance = self.game.balance
            self.game = BlackjackGame(num_decks=self.num_decks)
            self.game.balance = prev_balance

        # Reset counts & UI state
        self.running_count = 0
        self.true_count = 0.0
        self.hands_to_play = []
        self.dealer_hand = []
        self.round_over = True

        # Enable Deal & bet controls; disable play buttons
        self.set_play_buttons(False)
        self.new_round_button.setEnabled(True)
        self.increase_bet_button.setEnabled(True)
        self.decrease_bet_button.setEnabled(True)

        self.update_labels()
        self.advice_label.setText("Advice:")
        QMessageBox.information(self, "Reshuffle", "The shoe has been reshuffled. Counts reset.")


    # ---------- bet adjust ----------
    def increase_bet(self):
        if not self.hands_to_play:  # only before a round starts
            # ---------- NEW: step by min_bet, cap by spread and balance ----------
            new_bet = self.current_bet + self.min_bet
            max_allowed = min(self.min_bet * self.bet_spread, self.game.balance)
            if new_bet <= max_allowed:
                self.current_bet = new_bet
                self.update_labels()
            else:
                QMessageBox.warning(self, "Invalid Bet", f"Cannot exceed bet spread or balance (Max ${max_allowed}).")

    def decrease_bet(self):
        if not self.hands_to_play:  # only before a round starts
            # ---------- NEW: cannot go below table minimum ----------
            if self.current_bet > self.min_bet:
                self.current_bet -= self.min_bet
                self.update_labels()
            else:
                QMessageBox.warning(self, "Invalid Bet", f"Minimum bet is ${self.min_bet}.")

    # ---------- dealer finish / settle ----------
    def next_hand_or_end(self):
        self.current_hand_index += 1
        if self.current_hand_index < len(self.hands_to_play):
            self.update_labels()
            return

        dealer_total = self.game.calculate_hand(self.dealer_hand)

        # Dealer must hit until 17; H17 vs S17 rule
        while dealer_total < 17 or (dealer_total == 17 and self.rules["dealer_hits_soft_17"] and self.has_soft_17(self.dealer_hand)):
            if not self.game.deck:                   # NEED TO UPDATE THIS
                self.reshuffle_shoe()
            self.dealer_hand.append(self.game.deck.pop())                   # NEED TO UPDATE THIS
            self.update_running_count(self.dealer_hand[-1])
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
            bet = self.hand_bets[i]
            player_value = self.game.calculate_hand(hand)
            if len(hand) == 2 and player_value == 21:
                payout = int(bet * 2.5)
                self.game.balance += payout
                messages.append(f"Hand {i+1}: Blackjack! Win ${payout}.")
            elif player_value > 21:
                messages.append(f"Hand {i+1}: Bust. Dealer wins.")
            elif dealer_value > 21:
                payout = bet * 2
                self.game.balance += payout
                messages.append(f"Hand {i+1}: Dealer busts! Win ${bet * 2}.")
            elif player_value > dealer_value:
                payout = bet * 2
                self.game.balance += payout
                messages.append(f"Hand {i+1}: You win ${bet * 2}.")
            elif player_value < dealer_value:
                messages.append(f"Hand {i+1}: Dealer wins.")
            else:
                self.game.balance += bet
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

    # ---------- NEW: betting suggestion helpers ----------
    def compute_suggested_bet(self) -> int:
        """
        Simple Hi-Lo bet ramp (units of min_bet):
          TC < 1 -> 1 unit
          TC >=1 -> 2u
          TC >=2 -> 4u
          TC >=3 -> 6u
          TC >=4 -> 8u
          TC >=5 -> max spread
        Always capped by bet spread and current balance.
        """
        tc = self.true_count
        units = 1
        if tc >= 5:
            units = self.bet_spread
        elif tc >= 4:
            units = min(self.bet_spread, 8)
        elif tc >= 3:
            units = min(self.bet_spread, 6)
        elif tc >= 2:
            units = min(self.bet_spread, 4)
        elif tc >= 1:
            units = min(self.bet_spread, 2)
        else:
            units = 1

        suggested = self.min_bet * units
        # Don't suggest above available balance
        suggested = min(suggested, self.game.balance)
        # Also never suggest below minimum bet if player has at least min_bet balance
        if self.game.balance >= self.min_bet:
            suggested = max(suggested, self.min_bet)
        else:
            suggested = self.game.balance  # if balance under table min, show what's left
        return int(suggested)

    def update_suggested_bet(self):
        suggested = self.compute_suggested_bet()
        self.suggested_bet_label.setText(f"Suggested Bet: ${suggested}")
    # ---------- END NEW ----------


if __name__ == "__main__":
    app = QApplication(sys.argv)
    rules_popup = RulesPopup()
    rules_popup.show()
    sys.exit(app.exec())
