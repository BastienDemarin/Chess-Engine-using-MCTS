import math
import random
import subprocess
import time
from tqdm import tqdm
from environnement.chess_env import Gamestate, index_to_square

# Constants for mate scoring
MATE_BASE = 10000.0  # large base to dominate cp scores
MATE_PENALTY_PER_PLY = 1.0  # shorter mate => larger final score
STOCKFISH_PATH = "././stockfish/stockfish.exe"

class StockfishEvaluator:
    """Interface vers Stockfish. Retourne (cp_score, mate_in) where mate_in is None or int (positive means mate for side-to-move)."""

    def __init__(self, stockfish_path=STOCKFISH_PATH, nodes_per_eval=1000, quick_nodes_prior=100, leaf_nodes=5000, timeout=8.0):
        self.stockfish_path = stockfish_path
        self.nodes_per_eval = nodes_per_eval      # default medium "fast" eval used in many places
        self.quick_nodes_prior = quick_nodes_prior  # very fast prior
        self.leaf_nodes = leaf_nodes              # nodes used when checking leaf for mates
        self.timeout = timeout

        try:
            self.process = subprocess.Popen(
                stockfish_path,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            self._send_command("uci")
            self._wait_for("uciok")
            self._send_command("isready")
            self._wait_for("readyok")
        except FileNotFoundError:
            raise FileNotFoundError(f"Stockfish non trouvé à '{stockfish_path}'.")

        # cache: (root_fen, tuple(moves), nodes) -> (cp_score, mate_in)
        self.eval_cache = {}

    def _send_command(self, cmd):
        try:
            self.process.stdin.write(cmd + "\n")
            self.process.stdin.flush()
        except BrokenPipeError:
            raise RuntimeError("Stockfish process dead")

    def _wait_for(self, text, timeout=5.0):
        start = time.time()
        while True:
            if time.time() - start > timeout:
                raise TimeoutError(f"Timeout waiting for '{text}' from Stockfish")
            line = self.process.stdout.readline()
            if not line:
                continue
            line = line.strip()
            if text in line:
                return line

    def _parse_score_and_mate(self, lines):
        """
        Parse output lines to find the last 'score cp X' or 'score mate N'.
        Returns (cp_float, mate_in_or_None).
        cp_float is in pawns (e.g. 1.23)
        mate_in is integer (positive if mate for side-to-move, negative if being mated) per UCI convention.
        """
        mate_in = None
        cp = None
        for line in reversed(lines):
            if 'score mate' in line:
                parts = line.split()
                try:
                    idx = parts.index('mate') + 1
                    mate_in = int(parts[idx])
                    # UCI: positive mate N means side-to-move mates in N
                    return (None, mate_in)
                except Exception:
                    continue
            if 'score cp' in line:
                parts = line.split()
                try:
                    idx = parts.index('cp') + 1
                    cp = int(parts[idx]) / 100.0
                    return (cp, None)
                except Exception:
                    continue
        # fallback
        return (0.0, None)

    def evaluate_position_by_fen_and_moves(self, root_fen, moves_list, nodes=None, quick=False, force_leaf=False):
        """
        Evaluate a position by sending position fen <root_fen> moves <...> and go nodes N.
        Returns (cp, mate_in) as described above.
        nodes: override node budget (if None choose based on quick/leaf)
        quick: if True use quick_nodes_prior budget
        force_leaf: if True use leaf_nodes regardless of quick flag
        """
        if nodes is None:
            if force_leaf:
                nodes = self.leaf_nodes
            else:
                nodes = self.quick_nodes_prior if quick else self.nodes_per_eval

        key = (root_fen, tuple(moves_list), nodes)
        if key in self.eval_cache:
            return self.eval_cache[key]

        # compose position command
        if moves_list:
            moves_str = " ".join(moves_list)
            self._send_command(f"position fen {root_fen} moves {moves_str}")
        else:
            self._send_command(f"position fen {root_fen}")

        self._send_command(f"go nodes {nodes}")

        lines = []
        start = time.time()
        while True:
            if time.time() - start > self.timeout:
                break
            line = self.process.stdout.readline()
            if not line:
                continue
            line = line.strip()
            lines.append(line)
            if line.startswith("bestmove"):
                break

        cp, mate_in = self._parse_score_and_mate(lines)
        self.eval_cache[key] = (cp, mate_in)
        return (cp, mate_in)

    def clear_cache(self):
        self.eval_cache.clear()

    def close(self):
        try:
            self._send_command("quit")
            self.process.wait(timeout=2.0)
        except Exception:
            pass


class MCTSNode:
    def __init__(self, game_state, parent=None, move=None, move_uci=None):
        self.game_state = game_state
        self.parent = parent
        self.move = move
        self.move_uci = move_uci

        self.children = []
        self.visits = 0
        self.value = 0.0
        self.prior = 0.0

        self.untried_moves = self._get_all_legal_moves()
        self.is_terminal = game_state.is_checkmate() or game_state.is_stalemate()

    def _get_all_legal_moves(self):
        moves = []
        for piece_type, move_list in self.game_state.possible_moves.items():
            for from_sq, to_sq, prom in move_list:
                moves.append((piece_type, from_sq, to_sq, prom))
        return moves

    def is_fully_expanded(self):
        return len(self.untried_moves) == 0

    def best_child(self, c_param=1.41, prior_weight=0.5):
        best = None
        best_score = -float('inf')
        log_parent = math.log(self.visits + 1)
        for child in self.children:
            if child.visits == 0:
                exploitation = 0.0
            else:
                exploitation = child.value / child.visits
            exploration = c_param * math.sqrt(log_parent / (child.visits + 1e-9))
            prior = prior_weight * child.prior
            score = exploitation + exploration + prior
            if score > best_score:
                best_score = score
                best = child
        return best

    def expand(self):
        move = self.untried_moves.pop()
        piece_type, from_sq, to_sq, prom = move

        new_state = Gamestate()
        new_state.pos = self.game_state.pos.copy()
        new_state.white_to_play = self.game_state.white_to_play

        color = "white" if new_state.white_to_play else "black"
        new_state.move_piece(color, piece_type, from_sq, to_sq, prom)

        uci = index_to_square(from_sq) + index_to_square(to_sq)
        if prom:
            prom_letter = prom.lower()[0] if isinstance(prom, str) else str(prom).lower()[0]
            uci += prom_letter

        child = MCTSNode(new_state, parent=self, move=move, move_uci=uci)
        self.children.append(child)
        return child

    def backpropagate(self, value):
        self.visits += 1
        self.value += value
        if self.parent:
            self.parent.backpropagate(-value)


class MCTSStockfish:
    """
    MCTS that uses Stockfish evaluations and does a deep leaf eval to detect mates.
    API kept: search, get_best_move, close, print_stats
    """

    def __init__(self, stockfish_path=STOCKFISH_PATH, stockfish_depth=10, exploration_param=1.41):
        # we keep param name for compatibility but use nodes budgets inside evaluator
        self.evaluator = StockfishEvaluator(stockfish_path,
                                           nodes_per_eval=1000,
                                           quick_nodes_prior=80,
                                           leaf_nodes=7000,
                                           timeout=10.0)
        self.exploration_param = exploration_param
        self.prior_weight = 0.8

    def _root_fen(self, root_node):
        return root_node.game_state.pos.bitboard_to_fen()

    def _build_moves_from_root(self, root_node, node):
        moves = []
        cur = node
        while cur and cur.parent is not None:
            if cur.move_uci:
                moves.append(cur.move_uci)
            cur = cur.parent
        moves.reverse()
        return moves

    def _select(self, node):
        while not node.is_terminal:
            if not node.is_fully_expanded():
                return node
            node = node.best_child(self.exploration_param, prior_weight=self.prior_weight)
            if node is None:
                return node
        return node

    def _score_from_stockfish(self, root_fen, moves_list, nodes=None, quick=False, force_leaf=False, root_player_is_white=True):
        """
        Wrap evaluator and convert to a numeric value in [-1, 1] from root player's perspective.
        Handles mate detection (mate_in N) and returns value biased heavily towards mates.
        """
        cp, mate_in = self.evaluator.evaluate_position_by_fen_and_moves(root_fen, moves_list, nodes=nodes, quick=quick, force_leaf=force_leaf)

        # If mate found by Stockfish
        if mate_in is not None:
            # mate_in positive means side-to-move mates in mate_in plies
            # Determine whether mate benefits root player:
            # side_to_move at the leaf: need to determine from node, but we only have moves_list.
            # We'll infer: after applying moves_list, side_to_move flips len(moves_list) times.
            plies = len(moves_list)
            # side_to_move_at_leaf_white = root_player_is_white if plies % 2 == 0 else not root_player_is_white
            side_to_move_at_leaf_white = root_player_is_white if (plies % 2 == 0) else (not root_player_is_white)
            # If mate_in > 0 and side_to_move is same color as root_player => root player mates
            root_player_mates = (mate_in > 0 and side_to_move_at_leaf_white == root_player_is_white) or (mate_in < 0 and side_to_move_at_leaf_white != root_player_is_white)
            # The absolute value of mate_in (turn it positive)
            mate_distance = abs(mate_in)
            # Create a value where shorter mate == larger value
            if root_player_mates:
                val = (MATE_BASE - MATE_PENALTY_PER_PLY * mate_distance)  # big positive
            else:
                val = -(MATE_BASE - MATE_PENALTY_PER_PLY * mate_distance)  # big negative

            # Normalize to (-1, 1) but keep ordering between mates and cp's
            # We map +/-MATE_BASE -> +/-0.999999 and keep cp small
            normalized = math.copysign(0.999999, val)
            # Slightly adjust by mate distance so mate in 2 > mate in 6 for tie-breaking
            normalized = math.copysign(abs(normalized) * (1.0 - (mate_distance / 1000.0)), normalized)
            return normalized, True  # True indicates mate detected

        # No mate: cp is float in pawns (e.g. 1.23)
        # Convert cp -> normalized (-1..1) using tanh scaled
        scaled = math.tanh(cp / 5.0)
        # If root_player is black, invert (Stockfish cp is from white perspective)
        if not root_player_is_white:
            scaled = -scaled
        return scaled, False

    def _evaluate_and_propagate(self, root, node):
        """
        On evaluation we:
        - run a quick eval for prior (if not present)
        - run a deep eval at leaf to detect mate (force_leaf=True)
        - backpropagate appropriately
        """
        root_fen = self._root_fen(root)
        moves = self._build_moves_from_root(root, node)
        root_player_is_white = root.game_state.white_to_play

        # quick prior if missing
        if node.prior == 0.0:
            cp_quick, mate_quick = self.evaluator.evaluate_position_by_fen_and_moves(root_fen, moves, quick=True, force_leaf=False)
            # convert to normalized value relative to root player
            if mate_quick is not None:
                # If quick search already finds mate, treat as mate
                val = math.copysign(0.9999, mate_quick)
                node.prior = val
            else:
                val = math.tanh((cp_quick / 5.0) * (1.0 if root_player_is_white else -1.0))
                node.prior = val

        # deep leaf evaluation to detect mate (force leaf search)
        val, is_mate = self._score_from_stockfish(root_fen, moves, force_leaf=True, root_player_is_white=root_player_is_white)

        # If mate, we want to backpropagate a very large value so the path gets chosen.
        # Use value in [-1,1], but mates are ~ ±0.9999
        node.backpropagate(val)
        return is_mate

    def search(self, game_state, num_simulations=1000):
        root = MCTSNode(game_state)

        # Quick priors for some root children
        root_untried = list(root.untried_moves)
        random.shuffle(root_untried)
        quick_prior_budget = min(len(root_untried), 24)
        for _ in range(quick_prior_budget):
            mv = root_untried.pop()
            root.untried_moves.append(mv)
            child = root.expand()
            # assign quick prior
            root_fen = self._root_fen(root)
            moves = self._build_moves_from_root(root, child)
            cp_quick, mate_quick = self.evaluator.evaluate_position_by_fen_and_moves(root_fen, moves, quick=True)
            if mate_quick is not None:
                child.prior = math.copysign(0.9999, mate_quick)
            else:
                child.prior = math.tanh(cp_quick / 5.0 if root.game_state.white_to_play else -cp_quick / 5.0)

        # main loop
        for _ in tqdm(range(num_simulations)):
            node = self._select(root)
            if node is None:
                break

            if node.is_terminal:
                # terminal node: push extreme value and backprop
                if node.game_state.is_checkmate():
                    # if side to move at this terminal node is mated -> very bad for that side
                    # From root perspective, this is either +1 or -1 depending who is root player
                    # We'll set -0.9999 for the side to move being mated
                    val = -0.9999
                else:
                    val = 0.0
                node.backpropagate(val)
                continue

            # not terminal
            if not node.is_fully_expanded():
                child = node.expand()
                # evaluate child thoroughly (prior + leaf deep eval)
                is_mate = self._evaluate_and_propagate(root, child)
                # if mate found early we can continue to next simulation (path already backpropagated)
                continue
            else:
                # fully expanded internal node -> evaluate the node itself with deep eval
                self._evaluate_and_propagate(root, node)
                continue

        # pick best by visits then value
        if not root.children:
            return None
        best_child = max(root.children, key=lambda c: (c.visits, c.value))
        return best_child.move

    def get_best_move(self, game_state, time_limit=None, num_simulations=1000):
        if time_limit:
            root = MCTSNode(game_state)
            start = time.time()
            sims = 0
            # quick prior populate
            root_untried = list(root.untried_moves)
            random.shuffle(root_untried)
            quick_prior_budget = min(len(root_untried), 24)
            for _ in range(quick_prior_budget):
                root.untried_moves.append(root_untried.pop())
                child = root.expand()
                root_fen = self._root_fen(root)
                moves = self._build_moves_from_root(root, child)
                cp_quick, mate_quick = self.evaluator.evaluate_position_by_fen_and_moves(root_fen, moves, quick=True)
                if mate_quick is not None:
                    child.prior = math.copysign(0.9999, mate_quick)
                else:
                    child.prior = math.tanh(cp_quick / 5.0 if root.game_state.white_to_play else -cp_quick / 5.0)

            while time.time() - start < time_limit:
                node = self._select(root)
                if node is None:
                    break
                if node.is_terminal:
                    if node.game_state.is_checkmate():
                        node.backpropagate(-0.9999)
                    else:
                        node.backpropagate(0.0)
                else:
                    if not node.is_fully_expanded():
                        child = node.expand()
                        self._evaluate_and_propagate(root, child)
                    else:
                        self._evaluate_and_propagate(root, node)
                sims += 1

            print(f"Effectué {sims} simulations en {time_limit}s")
            if not root.children:
                return None
            best = max(root.children, key=lambda c: (c.visits, c.value))
            return best.move
        else:
            return self.search(game_state, num_simulations=num_simulations)

    def print_stats(self, game_state):
        root = MCTSNode(game_state)
        # small search to populate
        for _ in range(80):
            node = self._select(root)
            if node is None:
                break
            if not node.is_terminal and not node.is_fully_expanded():
                child = node.expand()
                # quick eval assign
                root_fen = self._root_fen(root)
                moves = self._build_moves_from_root(root, child)
                cp_quick, mate_quick = self.evaluator.evaluate_position_by_fen_and_moves(root_fen, moves, quick=True)
                if mate_quick is not None:
                    child.prior = math.copysign(0.9999, mate_quick)
                else:
                    child.prior = math.tanh(cp_quick / 5.0 if root.game_state.white_to_play else -cp_quick / 5.0)
                # then deep eval for backprop
                self._evaluate_and_propagate(root, child)
            else:
                self._evaluate_and_propagate(root, node)

        sorted_children = sorted(root.children, key=lambda c: c.visits, reverse=True)
        print("\nTop 5 coups:")
        for i, child in enumerate(sorted_children[:5]):
            piece_type, from_sq, to_sq, prom = child.move
            move_str = f"{piece_type} {index_to_square(from_sq)}->{index_to_square(to_sq)}"
            if prom:
                move_str += f"={prom}"
            win_rate = (child.value / child.visits + 1) / 2 if child.visits > 0 else 0
            print(f"{i+1}. {move_str}: {child.visits} visites, {win_rate:.2%} win rate")

    def close(self):
        self.evaluator.close()
