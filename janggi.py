#!/usr/bin/env python3
from __future__ import annotations

import random
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

FILES = "abcdefghi"
PIECE_VALUES = {"K": 10000, "R": 90, "C": 45, "H": 40, "E": 20, "G": 20, "S": 10}


@dataclass(frozen=True)
class Piece:
    side: str  # "CHO" or "HAN"
    kind: str  # K, G, E, H, R, C, S


Position = Tuple[int, int]
Move = Tuple[Position, Position]


class JanggiBoard:
    def __init__(self) -> None:
        self.board: Dict[Position, Piece] = {}
        self.turn = "CHO"
        self._setup()

    def _setup(self) -> None:
        self._place_back_rank(0, "HAN")
        self.board[(2, 1)] = Piece("HAN", "C")
        self.board[(2, 7)] = Piece("HAN", "C")
        for c in [0, 2, 4, 6, 8]:
            self.board[(3, c)] = Piece("HAN", "S")

        self._place_back_rank(9, "CHO")
        self.board[(7, 1)] = Piece("CHO", "C")
        self.board[(7, 7)] = Piece("CHO", "C")
        for c in [0, 2, 4, 6, 8]:
            self.board[(6, c)] = Piece("CHO", "S")

    def _place_back_rank(self, row: int, side: str) -> None:
        order = ["R", "H", "E", "G", "K", "G", "E", "H", "R"]
        for c, kind in enumerate(order):
            self.board[(row, c)] = Piece(side, kind)

    def copy(self) -> "JanggiBoard":
        new = JanggiBoard.__new__(JanggiBoard)
        new.board = dict(self.board)
        new.turn = self.turn
        return new

    def palace_contains(self, side: str, pos: Position) -> bool:
        r, c = pos
        if side == "HAN":
            return 0 <= r <= 2 and 3 <= c <= 5
        return 7 <= r <= 9 and 3 <= c <= 5

    def parse_coord(self, text: str) -> Optional[Position]:
        text = text.strip().lower()
        if len(text) < 2:
            return None
        f, n = text[0], text[1:]
        if f not in FILES or not n.isdigit():
            return None
        rank = int(n)
        if not 1 <= rank <= 10:
            return None
        return 10 - rank, FILES.index(f)

    def print_board(self) -> None:
        print("\n╔═══════════════════════════════════════════════╗")
        print(f"║                 JANGGI BOARD                 ║  Turn: {self.turn}")
        print("╠════╤════╤════╤════╤════╤════╤════╤════╤══════╣")
        for r in range(10):
            rank = 10 - r
            cells: List[str] = []
            for c in range(9):
                p = self.board.get((r, c))
                if p is None:
                    cells.append("  · ")
                else:
                    marker = "C" if p.side == "CHO" else "H"
                    cells.append(f"{marker}{p.kind:>2}")
            print(f"║{rank:>2} " + "│".join(cells) + "║")
            if r != 9:
                print("╟────┼────┼────┼────┼────┼────┼────┼────┼──────╢")
        print("╠════╧════╧════╧════╧════╧════╧════╧════╧══════╣")
        print("║    a    b    c    d    e    f    g    h    i ║")
        print("╚═══════════════════════════════════════════════╝")

    def path_clear(self, src: Position, dst: Position) -> bool:
        sr, sc = src
        dr, dc = dst
        step_r = (dr > sr) - (dr < sr)
        step_c = (dc > sc) - (dc < sc)
        r, c = sr + step_r, sc + step_c
        while (r, c) != (dr, dc):
            if (r, c) in self.board:
                return False
            r += step_r
            c += step_c
        return True

    def count_between(self, src: Position, dst: Position) -> int:
        sr, sc = src
        dr, dc = dst
        step_r = (dr > sr) - (dr < sr)
        step_c = (dc > sc) - (dc < sc)
        r, c = sr + step_r, sc + step_c
        cnt = 0
        while (r, c) != (dr, dc):
            if (r, c) in self.board:
                cnt += 1
            r += step_r
            c += step_c
        return cnt

    def _find_bridge(self, src: Position, dst: Position) -> Optional[Position]:
        sr, sc = src
        dr, dc = dst
        step_r = (dr > sr) - (dr < sr)
        step_c = (dc > sc) - (dc < sc)
        r, c = sr + step_r, sc + step_c
        while (r, c) != (dr, dc):
            if (r, c) in self.board:
                return (r, c)
            r += step_r
            c += step_c
        return None

    def valid_move(self, src: Position, dst: Position) -> Tuple[bool, str]:
        piece = self.board.get(src)
        if not piece:
            return False, "출발 칸에 기물이 없습니다."
        if piece.side != self.turn:
            return False, "현재 차례의 기물이 아닙니다."
        if src == dst:
            return False, "같은 칸 이동은 불가합니다."

        target = self.board.get(dst)
        if target and target.side == piece.side:
            return False, "아군이 있는 칸입니다."

        sr, sc = src
        dr, dc = dst
        vr, vc = dr - sr, dc - sc
        avr, avc = abs(vr), abs(vc)

        if piece.kind == "R":
            if sr != dr and sc != dc:
                return False, "차는 직선만 이동합니다."
            return (True, "") if self.path_clear(src, dst) else (False, "경로가 막혔습니다.")

        if piece.kind == "C":
            if sr != dr and sc != dc:
                return False, "포는 직선만 이동합니다."
            between = self.count_between(src, dst)
            if between != 1:
                return False, "포는 정확히 1개의 다리를 넘어야 합니다."
            bridge = self._find_bridge(src, dst)
            if bridge and self.board[bridge].kind == "C":
                return False, "포는 포를 다리로 넘을 수 없습니다."
            if target and target.kind == "C":
                return False, "포는 포를 잡을 수 없습니다."
            return True, ""

        if piece.kind == "H":
            if sorted((avr, avc)) != [1, 2]:
                return False, "마 이동이 아닙니다."
            block = (sr + (1 if vr > 0 else -1), sc) if avr == 2 else (sr, sc + (1 if vc > 0 else -1))
            return (True, "") if block not in self.board else (False, "마 다리가 막혔습니다.")

        if piece.kind == "E":
            if sorted((avr, avc)) != [2, 3]:
                return False, "상 이동이 아닙니다."
            if avr == 3:
                s1 = (sr + (1 if vr > 0 else -1), sc)
                s2 = (sr + (2 if vr > 0 else -1), sc + (1 if vc > 0 else -1))
            else:
                s1 = (sr, sc + (1 if vc > 0 else -1))
                s2 = (sr + (1 if vr > 0 else -1), sc + (2 if vc > 0 else -1))
            return (True, "") if s1 not in self.board and s2 not in self.board else (False, "상 길이 막혔습니다.")

        if piece.kind in {"G", "K"}:
            name = "사" if piece.kind == "G" else "장"
            if not self.palace_contains(piece.side, dst):
                return False, f"{name}는 궁 안에서만 이동합니다."
            if avr <= 1 and avc <= 1 and max(avr, avc) == 1:
                return True, ""
            return False, f"{name} 이동이 아닙니다."

        if piece.kind == "S":
            forward = -1 if piece.side == "CHO" else 1
            if (vr == forward and vc == 0) or (vr == 0 and avc == 1):
                return True, ""
            if self.palace_contains(piece.side, src) and self.palace_contains(piece.side, dst) and avr == 1 and avc == 1:
                return True, ""
            return False, "졸/병 이동이 아닙니다."

        return False, "알 수 없는 기물"

    def move(self, src: Position, dst: Position) -> Tuple[bool, str]:
        ok, msg = self.valid_move(src, dst)
        if not ok:
            return False, msg
        piece = self.board[src]
        captured = self.board.get(dst)
        self.board[dst] = piece
        del self.board[src]
        self.turn = "HAN" if self.turn == "CHO" else "CHO"
        if captured and captured.kind == "K":
            return True, f"{piece.side} 승리!"
        return True, "이동 완료"

    def apply_move_unchecked(self, move: Move) -> Optional[Piece]:
        src, dst = move
        captured = self.board.get(dst)
        self.board[dst] = self.board[src]
        del self.board[src]
        self.turn = "HAN" if self.turn == "CHO" else "CHO"
        return captured

    def undo_move_unchecked(self, move: Move, captured: Optional[Piece]) -> None:
        src, dst = move
        self.board[src] = self.board[dst]
        if captured is None:
            del self.board[dst]
        else:
            self.board[dst] = captured
        self.turn = "HAN" if self.turn == "CHO" else "CHO"

    def legal_moves_for(self, side: str) -> List[Move]:
        original_turn = self.turn
        self.turn = side
        moves: List[Move] = []
        for src, piece in list(self.board.items()):
            if piece.side != side:
                continue
            for r in range(10):
                for c in range(9):
                    dst = (r, c)
                    ok, _ = self.valid_move(src, dst)
                    if ok:
                        moves.append((src, dst))
        self.turn = original_turn
        return moves


class JanggiAI:
    def __init__(self, level: int, side: str) -> None:
        self.level = level
        self.side = side

    def choose_move(self, board: JanggiBoard) -> Optional[Move]:
        moves = board.legal_moves_for(self.side)
        if not moves:
            return None

        if self.level == 1:
            return random.choice(moves)

        if self.level == 2:
            captures = [m for m in moves if m[1] in board.board and board.board[m[1]].side != self.side]
            return random.choice(captures) if captures else random.choice(moves)

        depth = 1 if self.level == 3 else 2
        score, best = self._minimax(board, depth, -10**9, 10**9, True)
        return best if best else random.choice(moves)

    def _evaluate(self, board: JanggiBoard) -> int:
        score = 0
        for piece in board.board.values():
            val = PIECE_VALUES[piece.kind]
            score += val if piece.side == self.side else -val
        return score

    def _minimax(
        self,
        board: JanggiBoard,
        depth: int,
        alpha: int,
        beta: int,
        maximizing: bool,
    ) -> Tuple[int, Optional[Move]]:
        side = self.side if maximizing else ("HAN" if self.side == "CHO" else "CHO")
        moves = board.legal_moves_for(side)
        if depth == 0 or not moves:
            return self._evaluate(board), None

        best_move: Optional[Move] = None
        if maximizing:
            best_score = -10**9
            for mv in moves:
                captured = board.apply_move_unchecked(mv)
                score, _ = self._minimax(board, depth - 1, alpha, beta, False)
                board.undo_move_unchecked(mv, captured)
                if score > best_score:
                    best_score, best_move = score, mv
                alpha = max(alpha, best_score)
                if beta <= alpha:
                    break
            return best_score, best_move

        best_score = 10**9
        for mv in moves:
            captured = board.apply_move_unchecked(mv)
            score, _ = self._minimax(board, depth - 1, alpha, beta, True)
            board.undo_move_unchecked(mv, captured)
            if score < best_score:
                best_score, best_move = score, mv
            beta = min(beta, best_score)
            if beta <= alpha:
                break
        return best_score, best_move


class RecordStore:
    def __init__(self, path: Path) -> None:
        self.conn = sqlite3.connect(path)
        self._init_db()

    def _init_db(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                played_at TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'PVP',
                difficulty INTEGER,
                player_cho TEXT NOT NULL,
                player_han TEXT NOT NULL,
                winner TEXT NOT NULL,
                moves INTEGER NOT NULL
            )
            """
        )
        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(games)").fetchall()}
        if "mode" not in cols:
            self.conn.execute("ALTER TABLE games ADD COLUMN mode TEXT NOT NULL DEFAULT 'PVP'")
        if "difficulty" not in cols:
            self.conn.execute("ALTER TABLE games ADD COLUMN difficulty INTEGER")
        self.conn.commit()

    def add_game(
        self,
        player_cho: str,
        player_han: str,
        winner: str,
        moves: int,
        mode: str,
        difficulty: Optional[int],
    ) -> None:
        self.conn.execute(
            "INSERT INTO games(played_at, mode, difficulty, player_cho, player_han, winner, moves) VALUES(?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), mode, difficulty, player_cho, player_han, winner, moves),
        )
        self.conn.commit()

    def print_stats(self) -> None:
        print("\n📊 === 전적 ===")
        total = self.conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        print(f"총 대국 수: {total}")
        if total == 0:
            return
        rows = self.conn.execute("SELECT winner, COUNT(*) FROM games GROUP BY winner ORDER BY COUNT(*) DESC").fetchall()
        print("승리 횟수:")
        for winner, cnt in rows:
            print(f"- {winner}: {cnt}")

        print("\n최근 5경기:")
        recent = self.conn.execute(
            "SELECT played_at, mode, difficulty, player_cho, player_han, winner, moves FROM games ORDER BY id DESC LIMIT 5"
        ).fetchall()
        for played_at, mode, difficulty, cho, han, winner, moves in recent:
            diff_text = f"Lv.{difficulty}" if difficulty else "-"
            print(f"{played_at} | {mode}/{diff_text} | CHO:{cho} vs HAN:{han} | 승자:{winner} | 수:{moves}")


def run_game() -> None:
    print("\n🎮 한국 장기 게임")
    print("1) 2인 대국")
    print("2) 인공지능과 1:1")
    mode_raw = input("모드 선택 (1/2): ").strip()
    vs_ai = mode_raw == "2"

    player_cho = input("CHO(초) 이름: ").strip() or "CHO"
    player_han = input("HAN(한) 이름: ").strip() or "HAN"

    ai: Optional[JanggiAI] = None
    difficulty: Optional[int] = None
    if vs_ai:
        ai_side = input("AI가 둘 진영 (CHO/HAN, 기본 HAN): ").strip().upper() or "HAN"
        if ai_side not in {"CHO", "HAN"}:
            ai_side = "HAN"
        difficulty = int(input("AI 난이도 (1~4): ").strip() or "2")
        difficulty = min(4, max(1, difficulty))
        ai = JanggiAI(difficulty, ai_side)
        print(f"🤖 AI 설정: {ai_side}, 난이도 {difficulty}")

    store = RecordStore(Path("janggi_records.db"))
    board = JanggiBoard()
    move_count = 0

    while True:
        board.print_board()

        if ai and board.turn == ai.side:
            print("AI 생각 중...")
            chosen = ai.choose_move(board)
            if not chosen:
                winner = player_cho if ai.side == "HAN" else player_han
                print(f"AI가 둘 수 없어 {winner} 승리!")
                store.add_game(player_cho, player_han, winner, move_count, "PVE", difficulty)
                break
            src, dst = chosen
            ok, msg = board.move(src, dst)
            move_count += 1
            print(f"AI 수: {FILES[src[1]]}{10-src[0]} -> {FILES[dst[1]]}{10-dst[0]} | {msg}")
        else:
            cmd = input("명령 (move a4 a5 / stats / quit): ").strip().lower()
            if cmd == "quit":
                print("게임을 종료합니다.")
                break
            if cmd == "stats":
                store.print_stats()
                continue
            parts = cmd.split()
            if len(parts) != 3 or parts[0] != "move":
                print("형식: move <from> <to>")
                continue

            src = board.parse_coord(parts[1])
            dst = board.parse_coord(parts[2])
            if src is None or dst is None:
                print("좌표 형식 오류. 예: a1, e10")
                continue
            ok, msg = board.move(src, dst)
            print(msg)
            if not ok:
                continue
            move_count += 1

        if ok and "승리" in msg:
            winner = player_cho if "CHO" in msg else player_han
            mode = "PVE" if vs_ai else "PVP"
            store.add_game(player_cho, player_han, winner, move_count, mode, difficulty)
            store.print_stats()
            break


if __name__ == "__main__":
    run_game()
