"""
Grid and snapping utilities for the canvas.
"""


class GridSystem:
    def __init__(self, grid_size: int = 8):
        self.grid_size = grid_size
        self.snap_enabled = True
        self.grid_visible = True

    def snap(self, value: float) -> float:
        if not self.snap_enabled:
            return value
        return round(value / self.grid_size) * self.grid_size

    def snap_point(self, x: float, y: float) -> tuple[float, float]:
        return self.snap(x), self.snap(y)

    def snap_rect(self, x: float, y: float, w: float, h: float) -> tuple[float, float, float, float]:
        sx, sy = self.snap_point(x, y)
        sw = self.snap(w)
        sh = self.snap(h)
        return sx, sy, max(sw, self.grid_size), max(sh, self.grid_size)

    def nearest_guides(self, value: float, guides: list[float], threshold: float = 6.0) -> float:
        """Snap value to nearest guide line within threshold."""
        if not self.snap_enabled:
            return value
        for guide in guides:
            if abs(value - guide) <= threshold:
                return guide
        return value
