import random

class BitboardPosition:
    def __init__(self):
        self.white_pawns   = 0x000000000000FF00
        self.black_pawns   = 0x00FF000000000000
        self.white_rooks   = 0x0000000000000081
        self.black_rooks   = 0x8100000000000000
        self.white_knights = 0x0000000000000042
        self.black_knights = 0x4200000000000000
        self.white_bishops = 0x0000000000000024
        self.black_bishops = 0x2400000000000000
        self.white_queens  = 0x0000000000000008
        self.black_queens  = 0x0800000000000000
        self.white_king    = 0x0000000000000010
        self.black_king    = 0x1000000000000000

        # Castling availability
        self.white_can_castle_kingside = True
        self.white_can_castle_queenside = True
        self.black_can_castle_kingside = True
        self.black_can_castle_queenside = True

        # À qui de jouer ('w' ou 'b')
        self.side_to_move = 'w'
        self.en_passant_square = None

    @property
    def white_pieces(self):
        return (self.white_pawns | self.white_knights | self.white_bishops |
                self.white_rooks | self.white_queens | self.white_king)

    @property
    def black_pieces(self):
        return (self.black_pawns | self.black_knights | self.black_bishops |
                self.black_rooks | self.black_queens | self.black_king)

    @property
    def occupied(self):
        return self.white_pieces | self.black_pieces
    
    
    def bitboard_to_fen(self):
        """Convertit les bitboards en une notation FEN complète (sans demi-coups ni numéro de tour)."""
        piece_map = {
            'P': self.white_pawns, 'N': self.white_knights, 'B': self.white_bishops,
            'R': self.white_rooks, 'Q': self.white_queens, 'K': self.white_king,
            'p': self.black_pawns, 'n': self.black_knights, 'b': self.black_bishops,
            'r': self.black_rooks, 'q': self.black_queens, 'k': self.black_king,
        }

        fen_rows = []
        # On parcourt les 8 rangées de haut en bas (rang 8 → 1)
        for rank in range(7, -1, -1):
            row = ""
            empty_count = 0
            for file in range(8):
                square_index = rank * 8 + file  # 0 = a1, 63 = h8
                bit = 1 << square_index
                piece_char = None

                for symbol, bb in piece_map.items():
                    if bb & bit:
                        piece_char = symbol
                        break

                if piece_char:
                    if empty_count:
                        row += str(empty_count)
                        empty_count = 0
                    row += piece_char
                else:
                    empty_count += 1

            if empty_count:
                row += str(empty_count)
            fen_rows.append(row)
        
        board_fen = "/".join(fen_rows)

        # Castling rights
        castling = ""
        if self.white_can_castle_kingside: castling += "K"
        if self.white_can_castle_queenside: castling += "Q"
        if self.black_can_castle_kingside: castling += "k"
        if self.black_can_castle_queenside: castling += "q"
        if not castling:
            castling = "-"

        # En passant (non géré ici)
        en_passant = "-" if self.en_passant_square is None else index_to_square(self.en_passant_square)

        # On met tout ensemble : FEN complet (sans compteurs)
        fen = f"{board_fen} {self.side_to_move} {castling} {en_passant} 0 1"
        return fen
    
    def copy(self):
        """Crée une copie profonde de la position."""
        new_pos = BitboardPosition()
        new_pos.white_pawns = self.white_pawns
        new_pos.black_pawns = self.black_pawns
        new_pos.white_rooks = self.white_rooks
        new_pos.black_rooks = self.black_rooks
        new_pos.white_knights = self.white_knights
        new_pos.black_knights = self.black_knights
        new_pos.white_bishops = self.white_bishops
        new_pos.black_bishops = self.black_bishops
        new_pos.white_queens = self.white_queens
        new_pos.black_queens = self.black_queens
        new_pos.white_king = self.white_king
        new_pos.black_king = self.black_king
        # Copy castling rights
        new_pos.white_can_castle_kingside = self.white_can_castle_kingside
        new_pos.white_can_castle_queenside = self.white_can_castle_queenside
        new_pos.black_can_castle_kingside = self.black_can_castle_kingside
        new_pos.black_can_castle_queenside = self.black_can_castle_queenside

        new_pos.side_to_move = self.side_to_move
        new_pos.en_passant_square = self.en_passant_square
        return new_pos
    
    def print_bitmap(self):
        """
        Affiche tous les bitboards (blancs en haut, noirs en bas)
        sous forme de grilles 8x8 disposées 6 par 6.
        """
        white_bitboards = [
            ("White Pawns",   self.white_pawns),
            ("White Rooks",   self.white_rooks),
            ("White Knights", self.white_knights),
            ("White Bishops", self.white_bishops),
            ("White Queens",  self.white_queens),
            ("White King",    self.white_king),
        ]

        black_bitboards = [
            ("Black Pawns",   self.black_pawns),
            ("Black Rooks",   self.black_rooks),
            ("Black Knights", self.black_knights),
            ("Black Bishops", self.black_bishops),
            ("Black Queens",  self.black_queens),
            ("Black King",    self.black_king),
        ]

        def print_row_group(group):
            """Affiche un groupe de 6 bitboards sur une seule ligne."""
            titles = "   ".join(f"{name:^18}" for name, _ in group)
            print("\n" + titles)

            for rank in range(8):
                row_parts = []
                for _, board in group:
                    row = ""
                    for file in range(8):
                        square_index = 63 - (rank * 8 + (7 - file))
                        bit = (board >> square_index) & 1
                        row += "1 " if bit else ". "
                    row_parts.append(row)
                print("   ".join(row_parts))
            print()

        print_row_group(black_bitboards)
        print_row_group(white_bitboards)


def index_to_square(index: int) -> str:
    """Convertit un index 0–63 en notation (ex: 28 → 'e4')."""
    file = chr((index % 8) + ord('a'))
    rank = (index // 8) + 1
    return f"{file}{rank}"


def square_to_index(square: str) -> int:
    """Convertit une case (ex: 'e4') en index 0–63."""
    file = ord(square[0].lower()) - ord('a')
    rank = int(square[1]) - 1
    return rank * 8 + file


def print_bitboard(bitboard: int):
    """Affiche le bitboard sous forme de grille."""
    for row in range(7, -1, -1):
        line = ""
        for col in range(8):
            bit = row * 8 + col
            line += "1 " if (bitboard >> bit) & 1 else ". "
        print(f"{row+1} {line}")
    print("  a b c d e f g h\n")


def generate_pawn_attacks(position: BitboardPosition, white=True) -> int:
    """Génère toutes les cases attaquées par les pions (pour la détection d'échec)."""
    if white:
        pawns = position.white_pawns
        attacks_left = (pawns << 7) & 0x7f7f7f7f7f7f7f7f
        attacks_right = (pawns << 9) & 0xfefefefefefefefe
        return attacks_left | attacks_right
    else:
        pawns = position.black_pawns
        attacks_left = (pawns >> 9) & 0x7f7f7f7f7f7f7f7f
        attacks_right = (pawns >> 7) & 0xfefefefefefefefe
        return attacks_left | attacks_right


# Dans chess_env.py, remplacez TOUTE la fonction generate_pawn_moves par ceci :

def generate_pawn_moves(position: BitboardPosition, white=True) -> list[tuple[int, int, str]]:
    moves = []
    empty = ~position.occupied & 0xFFFFFFFFFFFFFFFF
    white_pieces = position.white_pieces
    black_pieces = position.black_pieces
    promotions = ["queen", "rook", "knight", "bishop"]

    if white:
        pawns = position.white_pawns
        enemy = black_pieces
        promotion_rank = 0xFF00000000000000  # 8th rank
        starting_rank = 0x000000000000FF00   # 2nd rank

        one_step = (pawns << 8) & empty
        two_step = ((pawns & starting_rank) << 8) & empty
        two_step = (two_step << 8) & empty
        
        captures_left = (pawns << 7) & enemy & 0x7f7f7f7f7f7f7f7f
        captures_right = (pawns << 9) & enemy & 0xfefefefefefefefe

        # Regular moves
        for to_sq in range(64):
            if (one_step >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq - 8, to_sq, prom))
                else:
                    moves.append((to_sq - 8, to_sq, None))
        for to_sq in range(64):
            if (two_step >> to_sq) & 1:
                moves.append((to_sq - 16, to_sq, None))

        # Captures
        for to_sq in range(64):
            if (captures_left >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq - 7, to_sq, prom))
                else:
                    moves.append((to_sq - 7, to_sq, None))
            if (captures_right >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq - 9, to_sq, prom))
                else:
                    moves.append((to_sq - 9, to_sq, None))
        
        # En passant
        if position.en_passant_square is not None:
            ep_sq = position.en_passant_square
            # Pions qui peuvent capturer en passant (à gauche ou à droite de la case ep)
            ep_attackers_left = (pawns << 7) & (1 << ep_sq) & 0x7f7f7f7f7f7f7f7f
            ep_attackers_right = (pawns << 9) & (1 << ep_sq) & 0xfefefefefefefefe
            
            if ep_attackers_left:
                from_sq = ep_sq - 7
                moves.append((from_sq, ep_sq, None))
            if ep_attackers_right:
                from_sq = ep_sq - 9
                moves.append((from_sq, ep_sq, None))
                
    else:  # Black pawns
        pawns = position.black_pawns
        enemy = white_pieces
        promotion_rank = 0x00000000000000FF  # 1st rank
        starting_rank = 0x00FF000000000000   # 7th rank

        one_step = (pawns >> 8) & empty
        two_step = ((pawns & starting_rank) >> 8) & empty
        two_step = (two_step >> 8) & empty
        
        captures_left = (pawns >> 9) & enemy & 0x7f7f7f7f7f7f7f7f
        captures_right = (pawns >> 7) & enemy & 0xfefefefefefefefe

        for to_sq in range(64):
            if (one_step >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq + 8, to_sq, prom))
                else:
                    moves.append((to_sq + 8, to_sq, None))
        for to_sq in range(64):
            if (two_step >> to_sq) & 1:
                moves.append((to_sq + 16, to_sq, None))

        for to_sq in range(64):
            if (captures_left >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq + 9, to_sq, prom))
                else:
                    moves.append((to_sq + 9, to_sq, None))
            if (captures_right >> to_sq) & 1:
                if (1 << to_sq) & promotion_rank:
                    for prom in promotions:
                        moves.append((to_sq + 7, to_sq, prom))
                else:
                    moves.append((to_sq + 7, to_sq, None))
        
        # En passant
        if position.en_passant_square is not None:
            ep_sq = position.en_passant_square
            # Pions qui peuvent capturer en passant
            ep_attackers_left = (pawns >> 9) & (1 << ep_sq) & 0x7f7f7f7f7f7f7f7f
            ep_attackers_right = (pawns >> 7) & (1 << ep_sq) & 0xfefefefefefefefe
            
            if ep_attackers_left:
                from_sq = ep_sq + 9
                moves.append((from_sq, ep_sq, None))
            if ep_attackers_right:
                from_sq = ep_sq + 7
                moves.append((from_sq, ep_sq, None))

    return moves


def generate_knight_attacks(sq: int) -> int:
    """Génère les cases attaquées par un cavalier à la position sq."""
    bit = 1 << sq
    notA = 0xfefefefefefefefe
    notAB = 0xfcfcfcfcfcfcfcfc
    notH = 0x7f7f7f7f7f7f7f7f
    notGH = 0x3f3f3f3f3f3f3f3f

    attacks = (
        ((bit << 17) & notA) |
        ((bit << 15) & notH) |
        ((bit << 10) & notAB) |
        ((bit << 6)  & notGH) |
        ((bit >> 17) & notH) |
        ((bit >> 15) & notA) |
        ((bit >> 10) & notGH) |
        ((bit >> 6)  & notAB)
    )
    return attacks


def generate_knight_moves(position: BitboardPosition, white=True) -> list[tuple[int, int]]:
    moves = []
    knights = position.white_knights if white else position.black_knights
    own_pieces = position.white_pieces if white else position.black_pieces
    not_own = ~own_pieces & 0xFFFFFFFFFFFFFFFF

    while knights:
        sq = (knights & -knights).bit_length() - 1
        knights &= knights - 1

        attacks = generate_knight_attacks(sq) & not_own

        for to_sq in range(64):
            if (attacks >> to_sq) & 1:
                moves.append((sq, to_sq))
    return moves


def ray_moves(start_sq: int, occupied: int, directions: list[int]) -> int:
    """Retourne les cases atteignables par une pièce à rayon (fou/tour/dame)."""
    attacks = 0
    for dir in directions:
        sq = start_sq
        while True:
            sq += dir
            if sq < 0 or sq >= 64:
                break
            if dir in [1, -1, 9, -7, 7, -9]:
                file_diff = abs((sq % 8) - ((sq - dir) % 8))
                if file_diff != 1:
                    break
            attacks |= 1 << sq
            if (occupied >> sq) & 1:
                break
    return attacks


def generate_sliding_moves(position: BitboardPosition, piece_bb: int, white: bool, directions: list[int]) -> list[tuple[int, int]]:
    moves = []
    own_pieces = position.white_pieces if white else position.black_pieces
    occupied = position.occupied
    not_own = ~own_pieces & 0xFFFFFFFFFFFFFFFF

    while piece_bb:
        sq = (piece_bb & -piece_bb).bit_length() - 1
        piece_bb &= piece_bb - 1
        attacks = ray_moves(sq, occupied, directions) & not_own

        for to_sq in range(64):
            if (attacks >> to_sq) & 1:
                moves.append((sq, to_sq))
    return moves


def generate_bishop_moves(position: BitboardPosition, white=True):
    directions = [9, 7, -7, -9]
    bishops = position.white_bishops if white else position.black_bishops
    return generate_sliding_moves(position, bishops, white, directions)


def generate_rook_moves(position: BitboardPosition, white=True):
    directions = [8, -8, 1, -1]
    rooks = position.white_rooks if white else position.black_rooks
    return generate_sliding_moves(position, rooks, white, directions)


def generate_queen_moves(position: BitboardPosition, white=True):
    directions = [8, -8, 1, -1, 9, 7, -7, -9]
    queens = position.white_queens if white else position.black_queens
    return generate_sliding_moves(position, queens, white, directions)


def generate_king_attacks(sq: int) -> int:
    """Génère les cases attaquées par un roi à la position sq."""
    bit = 1 << sq
    attacks = (
        (bit << 8) | (bit >> 8) |
        ((bit << 1) & 0xfefefefefefefefe) |
        ((bit >> 1) & 0x7f7f7f7f7f7f7f7f) |
        ((bit << 9) & 0xfefefefefefefefe) |
        ((bit << 7) & 0x7f7f7f7f7f7f7f7f) |
        ((bit >> 7) & 0xfefefefefefefefe) |
        ((bit >> 9) & 0x7f7f7f7f7f7f7f7f)
    )
    return attacks


def generate_king_moves(position: BitboardPosition, white=True):
    moves = []
    king = position.white_king if white else position.black_king
    own_pieces = position.white_pieces if white else position.black_pieces
    not_own = ~own_pieces & 0xFFFFFFFFFFFFFFFF

    sq = (king & -king).bit_length() - 1
    attacks = generate_king_attacks(sq) & not_own
    for to_sq in range(64):
        if (attacks >> to_sq) & 1:
            moves.append((sq, to_sq))

    # Add castling moves
    if white:
        # Kingside castling (e1 to g1, rook from h1 to f1)
        if (position.white_can_castle_kingside and
            not is_in_check(position, white=True) and
            not (position.occupied & 0x0000000000000060) and  # f1, g1 empty
            not is_square_attacked(position, square_to_index("f1"), False) and
            not is_square_attacked(position, square_to_index("g1"), False)):
            moves.append((square_to_index("e1"), square_to_index("g1")))
        
        # Queenside castling (e1 to c1, rook from a1 to d1)
        if (position.white_can_castle_queenside and
            not is_in_check(position, white=True) and
            not (position.occupied & 0x000000000000000E) and  # b1, c1, d1 empty
            not is_square_attacked(position, square_to_index("d1"), False) and
            not is_square_attacked(position, square_to_index("c1"), False)):
            moves.append((square_to_index("e1"), square_to_index("c1")))
    else:
        # Kingside castling (e8 to g8, rook from h8 to f8)
        if (position.black_can_castle_kingside and
            not is_in_check(position, white=False) and
            not (position.occupied & 0x6000000000000000) and  # f8, g8 empty
            not is_square_attacked(position, square_to_index("f8"), True) and
            not is_square_attacked(position, square_to_index("g8"), True)):
            moves.append((square_to_index("e8"), square_to_index("g8")))
        
        # Queenside castling (e8 to c8, rook from a8 to d8)
        if (position.black_can_castle_queenside and
            not is_in_check(position, white=False) and
            not (position.occupied & 0x0E00000000000000) and  # b8, c8, d8 empty
            not is_square_attacked(position, square_to_index("d8"), True) and
            not is_square_attacked(position, square_to_index("c8"), True)):
            moves.append((square_to_index("e8"), square_to_index("c8")))

    return moves




def is_square_attacked(position: BitboardPosition, square: int, by_white: bool) -> bool:
    """Vérifie si une case est attaquée par une couleur donnée."""
    
    # Attaques de pions
    pawn_attacks = generate_pawn_attacks(position, by_white)
    if (pawn_attacks >> square) & 1:
        return True
    
    # Attaques de cavaliers
    knights = position.white_knights if by_white else position.black_knights
    knight_attacks = 0
    temp_knights = knights
    while temp_knights:
        sq = (temp_knights & -temp_knights).bit_length() - 1
        temp_knights &= temp_knights - 1
        knight_attacks |= generate_knight_attacks(sq)
    if (knight_attacks >> square) & 1:
        return True
    
    # Attaques de fous et dames (diagonales)
    bishops = position.white_bishops if by_white else position.black_bishops
    queens = position.white_queens if by_white else position.black_queens
    diagonal_pieces = bishops | queens
    diagonal_dirs = [9, 7, -7, -9]
    temp_pieces = diagonal_pieces
    while temp_pieces:
        sq = (temp_pieces & -temp_pieces).bit_length() - 1
        temp_pieces &= temp_pieces - 1
        attacks = ray_moves(sq, position.occupied, diagonal_dirs)
        if (attacks >> square) & 1:
            return True
    
    # Attaques de tours et dames (lignes/colonnes)
    rooks = position.white_rooks if by_white else position.black_rooks
    straight_pieces = rooks | queens
    straight_dirs = [8, -8, 1, -1]
    temp_pieces = straight_pieces
    while temp_pieces:
        sq = (temp_pieces & -temp_pieces).bit_length() - 1
        temp_pieces &= temp_pieces - 1
        attacks = ray_moves(sq, position.occupied, straight_dirs)
        if (attacks >> square) & 1:
            return True
    
    # Attaques du roi
    king = position.white_king if by_white else position.black_king
    if king:
        king_sq = (king & -king).bit_length() - 1
        king_attacks = generate_king_attacks(king_sq)
        if (king_attacks >> square) & 1:
            return True
    
    return False


def is_in_check(position: BitboardPosition, white: bool) -> bool:
    """Vérifie si le roi de la couleur donnée est en échec."""
    king = position.white_king if white else position.black_king
    if not king:
        return False
    king_sq = (king & -king).bit_length() - 1
    return is_square_attacked(position, king_sq, not white)


class Gamestate():
    def __init__(self):
        self.pos = BitboardPosition()
        self.white_to_play = True
        self.possible_moves = self.generate_legal_moves()

    def generate_pseudo_legal_moves(self):
        color = self.white_to_play
        pseudo_legal = {
                "pawn": generate_pawn_moves(self.pos, white=color),
                "knight": [(f, t, None) for f, t in generate_knight_moves(self.pos, white=color)],
                "bishop": [(f, t, None) for f, t in generate_bishop_moves(self.pos, white=color)],
                "rook": [(f, t, None) for f, t in generate_rook_moves(self.pos, white=color)],
                "king": [(f, t, None) for f, t in generate_king_moves(self.pos, white=color)],
                "queen": [(f, t, None) for f, t in generate_queen_moves(self.pos, white=color)]
        }
        return pseudo_legal

    def generate_legal_moves(self):
        pseudo_legal = self.generate_pseudo_legal_moves()
        legal_moves = {piece_type: [] for piece_type in pseudo_legal.keys()}
        color_str = "white" if self.white_to_play else "black"

        for piece_type, moves in pseudo_legal.items():
                for from_sq, to_sq, prom in moves:
                        temp_pos = self.pos.copy()
                        self._apply_move_to_position(temp_pos, color_str, piece_type, from_sq, to_sq, prom)
                        if not is_in_check(temp_pos, self.white_to_play):
                                legal_moves[piece_type].append((from_sq, to_sq, prom))
        
        return legal_moves

    def _apply_move_to_position(self, pos, color, piece_type, from_square, to_square, promotion=None):
        """Applique un coup à une position (utilisé pour la simulation)."""
        bitboards = {
            ("white", "pawn"): pos.white_pawns,
            ("white", "knight"): pos.white_knights,
            ("white", "bishop"): pos.white_bishops,
            ("white", "rook"): pos.white_rooks,
            ("white", "queen"): pos.white_queens,
            ("white", "king"): pos.white_king,
            ("black", "pawn"): pos.black_pawns,
            ("black", "knight"): pos.black_knights,
            ("black", "bishop"): pos.black_bishops,
            ("black", "rook"): pos.black_rooks,
            ("black", "queen"): pos.black_queens,
            ("black", "king"): pos.black_king,
        }

        enemy_color = "black" if color == "white" else "white"

        # Update castling rights
        if color == "white":
                if piece_type == "king":
                        pos.white_can_castle_kingside = False
                        pos.white_can_castle_queenside = False
                elif piece_type == "rook":
                        if from_square == square_to_index("h1"):
                                pos.white_can_castle_kingside = False
                        elif from_square == square_to_index("a1"):
                                pos.white_can_castle_queenside = False
        else:
                if piece_type == "king":
                        pos.black_can_castle_kingside = False
                        pos.black_can_castle_queenside = False
                elif piece_type == "rook":
                        if from_square == square_to_index("h8"):
                                pos.black_can_castle_kingside = False
                        elif from_square == square_to_index("a8"):
                                pos.black_can_castle_queenside = False

        # Handle captures affecting enemy rooks
        for etype in ["rook"]:
                bb = bitboards[(enemy_color, etype)]
                if (bb >> to_square) & 1:
                        if enemy_color == "white":
                                if to_square == square_to_index("h1"):
                                        pos.white_can_castle_kingside = False
                                elif to_square == square_to_index("a1"):
                                        pos.white_can_castle_queenside = False
                        else:
                                if to_square == square_to_index("h8"):
                                        pos.black_can_castle_kingside = False
                                elif to_square == square_to_index("a8"):
                                        pos.black_can_castle_queenside = False


        old_en_passant = pos.en_passant_square
        pos.en_passant_square = None
        
        # Détection du mouvement de 2 cases d'un pion (active en passant)
        if piece_type == "pawn":
            if abs(to_square - from_square) == 16:  # Mouvement de 2 cases
                # La case en passant est la case intermédiaire
                ep_square = (from_square + to_square) // 2
                pos.en_passant_square = ep_square
            
            # Gérer la capture en passant
            if old_en_passant is not None and to_square == old_en_passant:
                # C'est une prise en passant ! Supprimer le pion capturé
                if color == "white":
                    captured_pawn_sq = to_square - 8
                    pos.black_pawns &= ~(1 << captured_pawn_sq)
                else:
                    captured_pawn_sq = to_square + 8
                    pos.white_pawns &= ~(1 << captured_pawn_sq)

        # Handle castling moves
        if piece_type == "king":
            if color == "white" and from_square == square_to_index("e1"):
                if to_square == square_to_index("g1"):  # Kingside
                    # Move rook inside bitboards, not pos.white_rooks
                    rook_bb = bitboards[("white", "rook")]
                    rook_bb &= ~(1 << square_to_index("h1"))
                    rook_bb |= (1 << square_to_index("f1"))
                    bitboards[("white", "rook")] = rook_bb

                elif to_square == square_to_index("c1"):  # Queenside
                    rook_bb = bitboards[("white", "rook")]
                    rook_bb &= ~(1 << square_to_index("a1"))
                    rook_bb |= (1 << square_to_index("d1"))
                    bitboards[("white", "rook")] = rook_bb

            elif color == "black" and from_square == square_to_index("e8"):
                if to_square == square_to_index("g8"):
                    rook_bb = bitboards[("black", "rook")]
                    rook_bb &= ~(1 << square_to_index("h8"))
                    rook_bb |= (1 << square_to_index("f8"))
                    bitboards[("black", "rook")] = rook_bb

                elif to_square == square_to_index("c8"):
                    rook_bb = bitboards[("black", "rook")]
                    rook_bb &= ~(1 << square_to_index("a8"))
                    rook_bb |= (1 << square_to_index("d8"))
                    bitboards[("black", "rook")] = rook_bb


        # Supprimer une éventuelle pièce ennemie sur la case cible
        for etype in ["pawn", "knight", "bishop", "rook", "queen", "king"]:
            bb = bitboards[(enemy_color, etype)]
            if (bb >> to_square) & 1:
                bb &= ~(1 << to_square)
                bitboards[(enemy_color, etype)] = bb


        # Handle pawn promotion
        if piece_type == "pawn" and promotion:
                bb = bitboards[(color, "pawn")]
                bb &= ~(1 << from_square)  # Remove pawn
                bitboards[(color, "pawn")] = bb
                # Add promoted piece
                bb = bitboards[(color, promotion)]
                bb |= (1 << to_square)
                bitboards[(color, promotion)] = bb
        else:
                # Regular move
                bb = bitboards[(color, piece_type)]
                bb = (bb & ~(1 << from_square)) | (1 << to_square)
                bitboards[(color, piece_type)] = bb

        # Mettre à jour les bitboards
        pos.white_pawns = bitboards[("white", "pawn")]
        pos.white_knights = bitboards[("white", "knight")]
        pos.white_bishops = bitboards[("white", "bishop")]
        pos.white_rooks = bitboards[("white", "rook")]
        pos.white_queens = bitboards[("white", "queen")]
        pos.white_king = bitboards[("white", "king")]
        pos.black_pawns = bitboards[("black", "pawn")]
        pos.black_knights = bitboards[("black", "knight")]
        pos.black_bishops = bitboards[("black", "bishop")]
        pos.black_rooks = bitboards[("black", "rook")]
        pos.black_queens = bitboards[("black", "queen")]
        pos.black_king = bitboards[("black", "king")]

    def move_piece(self, color: str, piece_type: str, from_square: int, to_square: int, promotion: str = None):
        """Déplace une pièce et met à jour l'état du jeu."""
        self._apply_move_to_position(self.pos, color, piece_type, from_square, to_square, promotion)
        
        # Changer le joueur actif PUIS mettre à jour side_to_move
        self.white_to_play = not self.white_to_play
        self.pos.side_to_move = 'w' if self.white_to_play else 'b'
        
        self.possible_moves = self.generate_legal_moves()




    def play_random_move(self):
        legal_moves = self.possible_moves
        all_moves = [(ptype, f, t, p) for ptype, moves in legal_moves.items() for f, t, p in moves]
        if not all_moves:
                return False

        piece_type, from_sq, to_sq, prom = random.choice(all_moves)
        color = "white" if self.white_to_play else "black"

        self.move_piece(color, piece_type, from_sq, to_sq, prom)
        return (piece_type, from_sq, to_sq, prom)

    def is_checkmate(self):
        """Vérifie si c'est échec et mat."""
        if not is_in_check(self.pos, self.white_to_play):
            return False
        # Échec et mat si en échec et aucun coup légal
        return all(len(moves) == 0 for moves in self.possible_moves.values())

    def is_stalemate(self):
        """Vérifie si c'est pat."""
        if is_in_check(self.pos, self.white_to_play):
            return False
        # Pat si pas en échec et aucun coup légal
        return all(len(moves) == 0 for moves in self.possible_moves.values())

    def print_board(self):
        position = self.pos
        piece_unicode = {
            'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
            'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚'
        }

        for rank in range(7, -1, -1):
            line = f"{rank+1} "
            for file in range(8):
                sq = rank * 8 + file
                char = '.'

                if (position.white_pawns >> sq) & 1: char = piece_unicode['P']
                elif (position.white_knights >> sq) & 1: char = piece_unicode['N']
                elif (position.white_bishops >> sq) & 1: char = piece_unicode['B']
                elif (position.white_rooks >> sq) & 1: char = piece_unicode['R']
                elif (position.white_queens >> sq) & 1: char = piece_unicode['Q']
                elif (position.white_king >> sq) & 1: char = piece_unicode['K']
                elif (position.black_pawns >> sq) & 1: char = piece_unicode['p']
                elif (position.black_knights >> sq) & 1: char = piece_unicode['n']
                elif (position.black_bishops >> sq) & 1: char = piece_unicode['b']
                elif (position.black_rooks >> sq) & 1: char = piece_unicode['r']
                elif (position.black_queens >> sq) & 1: char = piece_unicode['q']
                elif (position.black_king >> sq) & 1: char = piece_unicode['k']

                line += char + " "
            print(line)
        print("  a b c d e f g h\n")



# Test
if __name__ == "__main__":
    state = Gamestate()
    state.print_board()
    print("Coups légaux initiaux:", {k: len(v) for k, v in state.possible_moves.items()})

    # Test castling
    print("\nTesting kingside castling for White:")
    state.move_piece("white", "knight", square_to_index("g1"), square_to_index("f3"))
    state.move_piece("black", "pawn", square_to_index("e7"), square_to_index("e5"))
    state.move_piece("white", "bishop", square_to_index("f1"), square_to_index("c4"))
    state.move_piece("black", "pawn", square_to_index("d7"), square_to_index("d5"))
    state.move_piece("white", "king", square_to_index("e1"), square_to_index("g1"))  # Kingside castling
    state.print_board()

    # Reset for pawn promotion test
    state = Gamestate()
    print("\nTesting pawn promotion:")
    state.pos.white_pawns &= ~(1 << square_to_index("b2"))  # Clear b2 pawn
    state.pos.white_pawns |= (1 << square_to_index("b7"))   # Place pawn on b7
    print(state.generate_legal_moves())
    state.move_piece("white", "pawn", square_to_index("b7"), square_to_index("b8"), "queen")
    state.print_board()
    state.pos.print_bitmap()
    print(f"Échec: {is_in_check(state.pos, state.white_to_play)}")
    print(f"Échec et mat: {state.is_checkmate()}")

    print("================================RANDOM GAME================================")
    for j in (range(1000)):    
        state = Gamestate()
        i = 0
        while not state.is_checkmate() and not state.is_stalemate() and i < 150:
                state.play_random_move()
                i += 1

        #print(f"nombre de coups : {i}")
        #print(f"status : mat {state.is_checkmate()}, pat {state.is_stalemate()}")
        #state.print_board()
