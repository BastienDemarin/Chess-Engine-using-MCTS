# Python Chess – Moteur d’échecs avec Pygame + MCTS + Stockfish

<div align="center">

**Aperçu de l’interface (image ici)**  
*(Insérez ici une capture d’écran du plateau d'échecs)*

</div>

---

## Description du projet

Ce projet est un jeu d’échecs complet développé en **Python**, utilisant :

- **Pygame** pour l’affichage graphique et l’interaction utilisateur  
- Un **MCTS (Monte Carlo Tree Search)** personnalisé comme moteur de décision  
- **Stockfish** comme évaluateur interne (prior, évaluation de feuille, détection de mates)  
- Des **bitboards** pour représenter efficacement la position  
- Un environnement d’échecs fait maison (mouvements, règles, détections de conditions finales)

Il propose deux modes de jeu :

- **Player vs Player (PvP)**  
- **Player vs Computer (IA MCTS)**

Ce projet est idéal pour comprendre :
- la logique bas niveau d’un moteur d’échecs,
- l’intégration d’un moteur externe comme Stockfish,
- la prise de décision via MCTS,
- la gestion graphique d’un jeu en Pygame.

---

## Structure du projet

python_chess/
│
├── stockfish/
│ └── stockfish.exe # Moteur Stockfish intégré (ou à déposer ici)
│
├── assets/
│ └── pieces/ # Images PNG des pièces
│
├── src/
│ ├── engine/
│ │ └── FishyMCTS.py # Implémentation du MCTS + Stockfish
│ │
│ ├── environnement/
│ │ ├── chess_env.py # Représentation interne, règles, bitboards, génération des coups
│ │ └── chess_board.py # Gestion de l'affichage Pygame et du plateau
│ │
│ ├── play_pvp.py # Mode Joueur vs Joueur
│ └── play_computer.py # Mode Joueur vs IA (MCTS)
│
└── README.md


---

## Fonctionnalités

### Jeu complet
- Plateau d’échecs entièrement jouable
- Déplacement des pièces avec souris
- Promotion, roque, prise en passant, détection de mat/patif

### IA MCTS + Stockfish
- MCTS exploratoire pour choisir les coups
- Évaluations rapides et profondes via Stockfish
- Capacité à détecter des mats en plusieurs coups
- Système de priors basé sur l’évaluation Stockfish

