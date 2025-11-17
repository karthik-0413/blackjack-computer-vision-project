# Title of Project - Blackjack Assistant

# Team Members
1. Karthik Raja - kar304@pitt.edu
2. Tomas Kaiser - tok48@pitt.edu
3. Rushabh Patel - rup55@pitt.edu

# Project Description
This project will be an AI-driven Blackjack Assistant that uses computer vision to detect cards in real time and provide optimal play moves to the player. The system will consist of a camera that will be used as a tool in order to help the computer vision algorithm to detect the cards that have been dealt to the players. The algorithm within the software will then use the data collected with the help of the camera in order to use mathematical and statistical operations in order to provide the player with the most optimal move: Hit, Stand, or Double Down. The algorithm will be based on a ML model in order for the system to have improved decision-making dynamically. We would also need to have a UI for this system in order to present the player with the most optimal move and to let the program know what the player decided to do. The user would need to let the program know how many people are playing blackjack with them. The UI would update with the cards detected by the camera dynamically, and present the player with the best move to make. 

# Milestones for the Project
* Tested Counting Cards & Blackjack Algorithm
    * One of the intensive algorithms we would need to develop is for the fact that we would need to count cards in order to predict the probabilty of the next card that will be dealt to the players. The counting cards method is where the player would often keep track of high and llow value cards that have been dealt. Most people assign values to different cards, such as +1 for low cards (2-6), 0 for neutral cards (7-9), and -1 for high cards (10s and Aces). They would update their current count based on the cards on the table and take that count into consideration for the next move. 
* Tested Math and Statistical Portion of the Algorithm
    * Another algorithm that we would need to implement is the math and statistical part of Blackjack. It, essentially, uses the fundamentals of probability in order to help the player make the best move for their current hand. Some of these key concepts are from Discrete Math, such as Expected Value, Probabilty Calculations, Combinations, and Permutations as well. 
* Integrated the Live Camera into the Algorithm
    * The point of integration for this system would be integrating the camera to the software algorithms being implemented. The need for the camera comes into play when we need to detect what cards have been dealt to each player in the game. The computer vision algorithm we develop would be mainly for the camera and we would use the data from the camera in order to run the algorithms mentioned above. 

## Overview of Blackjack

Blackjack is a popular casino table game where players compete against the dealer. The objective is to get as close to 21 as possible without going over (busting). Each card is assigned a value: numbered cards are worth their face value, face cards are worth 10, and Aces can be worth 1 or 11 depending on the situation.

### Gameplay
- Both the player and dealer are dealt two cards. The player's cards are visible, while only one of the dealer's cards is shown.
- Players can choose from the following actions:
    - **Hit**: Draw another card.
    - **Stand**: End their turn.
    - **Double Down**: Double their initial bet and receive one final card.
    - **Split**: If dealt two cards of the same value, split them into two hands with an additional bet equal to the original.
- If the player is dealt an Ace and a 10-value card, they achieve "Blackjack" and win 3:2 of their bet, provided the dealer does not also have Blackjack.
- If the dealer shows an Ace, players can place an **insurance** side bet (up to half their original bet) against the dealer having Blackjack. If the dealer has Blackjack, the insurance bet pays 2:1, but the original bet is lost.

### Dealer Rules
- The dealer reveals their hidden card after all players have acted.
- The dealer must hit until their hand totals at least 17.
- If the dealer busts, all remaining players win. If the dealer stands, players with higher totals win, lower totals lose, and ties result in a "push" (no money lost or gained).

### Strategy and Advantage
Blackjack is unique among casino games due to its skill component:
- **Basic Strategy**: A mathematically optimal set of decisions for every possible hand, reducing the house edge to approximately 0.5%.
- **Card Counting**: A strategy to track the ratio of high to low cards remaining in the shoe. A high count favors the player, while a low count favors the dealer. This strategy, combined with deviations from basic strategy, can give the player up to a 2% edge over the house.

### Program Relevance
Our program will use visual recognition to detect cards on a blackjack table and tell the player what decisions to make such as bet sizing and how to play each hand to maximize return.
