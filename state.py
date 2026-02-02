class Canvas:
    def __init__(self, size):
        self.size = size
        self.grid = [[(255, 255, 255) for _ in range(size)] for _ in range(size)]

    def update_pixel(self, x, y, color):
        if 0 <= x < self.size and 0 <= y < self.size:
            self.grid[x][y] = tuple(color)
            return True
        return False

    # cooldown completely disabled
    def can_update(self, x, y, cooldown_seconds=None):
        return True

    def get_state(self):
        return {
            "grid": self.grid
        }

    def set_state(self, state):
        self.grid = state["grid"]
