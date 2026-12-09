"""Minimal Rubik's Cube executor for a restricted move set.

Given a starting front face (string of length 9, row-major) and a list of
moves in standard Singmaster-style notation (F, U, D, y with optional ' or 2),
this module applies the moves and returns the resulting cube state. The allowed
moves are:
  - F, F', F2 : Front face quarter/half turns
  - U, U', U2 : Up face quarter/half turns
  - D, D', D2 : Down face quarter/half turns
  - y, y', y2 : Whole-cube rotation about the vertical axis (through U/D)

Only the above turns are implemented, as requested. The caller may choose which
physical face starts as "front" via `front_face_name` (defaults to F); the move
notation remains relative to that chosen front.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

Face = List[List[str]]
Faces = Dict[str, Face]
Coord = Tuple[int, int, int]


def _chunk_front(front: str) -> Face:
    if len(front) != 9:
        raise ValueError("Front face string must be exactly 9 characters.")
    return [list(front[i : i + 3]) for i in range(0, 9, 3)]


def _face_to_coord(face: str, row: int, col: int) -> Coord:
    if face == "U":
        return (col - 1, 1, 1 - row)
    if face == "D":
        return (col - 1, -1, row - 1)
    if face == "F":
        return (col - 1, 1 - row, 1)
    if face == "B":
        return (1 - col, 1 - row, -1)
    if face == "R":
        return (1, 1 - row, 1 - col)
    if face == "L":
        return (-1, 1 - row, col - 1)
    raise ValueError(f"Invalid face '{face}'")


def _coord_to_face(coord: Coord) -> Tuple[str, int, int]:
    x, y, z = coord
    if z == 1:
        return "F", 1 - y, x + 1
    if z == -1:
        return "B", 1 - y, 1 - x
    if x == 1:
        return "R", 1 - y, 1 - z
    if x == -1:
        return "L", 1 - y, z + 1
    if y == 1:
        return "U", 1 - z, x + 1
    if y == -1:
        return "D", z + 1, x + 1
    raise ValueError(f"Coordinate not on cube surface: {coord}")


def _rotate_coord(coord: Coord, axis: str, direction: int) -> Coord:
    """Rotate coordinate 90°.

    direction: +1 for clockwise when looking along the +axis, -1 for counter.
    """
    x, y, z = coord
    if axis == "x":
        return (
            x,
            z * direction,
            -y * direction,
        )
    if axis == "y":
        return (
            z * direction,
            y,
            -x * direction,
        )
    if axis == "z":
        return (
            -y * direction,
            x * direction,
            z,
        )
    raise ValueError(f"Invalid axis '{axis}'")


@dataclass
class Cube:
    positions: Dict[Coord, str]

    @classmethod
    def solved(cls, front_override: str, front_face_name: str = "F") -> "Cube":
        colors = {
            "U": "U",
            "D": "D",
            "F": "F",
            "B": "B",
            "L": "L",
            "R": "R",
        }
        positions: Dict[Coord, str] = {}
        for face, color in colors.items():
            for r in range(3):
                for c in range(3):
                    coord = _face_to_coord(face, r, c)
                    positions[coord] = color
        # Apply the provided front face sticker layout.
        front_face = _chunk_front(front_override)
        for r in range(3):
            for c in range(3):
                coord = _face_to_coord(front_face_name.upper(), r, c)
                positions[coord] = front_face[r][c]
        return cls(positions)

    def _rotate_layer(self, axis: str, layer_value: int, clockwise: bool) -> None:
        """Rotate a single layer or the whole cube about axis."""
        direction = 1 if clockwise else -1
        # If rotating the negative face (e.g., D or B or L), viewing direction flips.
        if layer_value < 0:
            direction *= -1
        updates: Dict[Coord, str] = {}
        for coord, sticker in self.positions.items():
            x, y, z = coord
            match axis:
                case "x":
                    match_layer = x == layer_value or layer_value is None
                case "y":
                    match_layer = y == layer_value or layer_value is None
                case "z":
                    match_layer = z == layer_value or layer_value is None
                case _:
                    raise ValueError(f"Invalid axis '{axis}'")
            if match_layer:
                updates[_rotate_coord(coord, axis, direction)] = sticker
            else:
                updates[coord] = sticker
        self.positions = updates

    def move(self, token: str) -> None:
        token = token.strip()
        if not token:
            return
        base = token[0].lower()
        suffix = token[1:] if len(token) > 1 else ""
        if suffix not in ("", "'", "2"):
            raise ValueError(f"Unsupported move modifier in '{token}'")
        times = 2 if suffix == "2" else 1
        clockwise = suffix != "'"

        for _ in range(times):
            if base == "f":
                self._rotate_layer("z", 1, clockwise)
            elif base == "u":
                self._rotate_layer("y", 1, clockwise)
            elif base == "d":
                self._rotate_layer("y", -1, clockwise)
            elif base == "y":  # whole-cube rotation about vertical axis
                self._rotate_layer("y", None, clockwise)
            else:
                raise ValueError(f"Move '{token}' is not allowed.")

    def apply(self, moves: Iterable[str]) -> None:
        for mv in moves:
            self.move(mv)

    def faces(self) -> Faces:
        result: Faces = {f: [["" for _ in range(3)] for _ in range(3)] for f in "UDFBLR"}
        for coord, sticker in self.positions.items():
            face, r, c = _coord_to_face(coord)
            result[face][r][c] = sticker
        return result

    def is_solved(self) -> bool:
        for face, grid in self.faces().items():
            color = grid[0][0]
            if any(cell != color for row in grid for cell in row):
                return False
        return True


def apply_solution(front_face: str, moves: Iterable[str], front_face_name: str = "F") -> Cube:
    """Create a cube with the provided front face, apply moves, and return it.

    front_face_name: which face gets the provided 9-character string (default 'F').
    """
    cube = Cube.solved(front_face, front_face_name=front_face_name)
    cube.apply(moves)
    return cube


if __name__ == "__main__":
    # Example usage
    example_front = "GGGGGGGGG"  # front face row-major
    example_moves = ["F", "U", "U'", "D2", "y"]
    cube = apply_solution(example_front, example_moves, front_face_name="F")
    print("Final faces:")
    for face, grid in cube.faces().items():
        print(face)
        for row in grid:
            print(" ".join(row))
        print()
    print("Solved?", cube.is_solved())

