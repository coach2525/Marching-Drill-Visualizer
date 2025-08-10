from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from typing import List, Dict

import conte

# --- 定数 ---
GRID_UNITS = 56
OUTPUT_FILENAME = "trajectory.pdf"
CANVAS_SIZE_CM = 18


class PDFVisualizer:
    def __init__(self, processed_data: Dict, filename: str):
        if not processed_data:
            raise ValueError("Processed data is empty or invalid.")
        self.data = processed_data
        self.filename = filename
        self.pagesize = A4
        self.canvas = canvas.Canvas(self.filename, pagesize=self.pagesize)
        self.canvas.setTitle("Marching Trajectory")

    def generate_pdf(self):
        self._draw_text_elements()
        self._setup_coordinates()
        self._draw_grid()
        self._draw_trajectory()
        self._draw_points()
        self.canvas.save()
        print(f"\n''{self.filename}'' を生成しました。")

    def _setup_coordinates(self):
        canvas_width, canvas_height = self.pagesize
        margin_x = (canvas_width - CANVAS_SIZE_CM * cm) / 2
        margin_y = (canvas_height - CANVAS_SIZE_CM * cm) / 2
        self.canvas.translate(
            margin_x + (CANVAS_SIZE_CM * cm) / 2, margin_y + (CANVAS_SIZE_CM * cm) / 2
        )
        scale = (CANVAS_SIZE_CM * cm) / GRID_UNITS
        self.canvas.scale(scale, scale)

    def _draw_text_elements(self):
        title = self.data.get("title", "Not set")
        inst = self.data.get("instrument", "Not set")
        total_beats = self.data.get("total_beats", 0)

        canvas_width, canvas_height = self.pagesize
        draw_area_size = CANVAS_SIZE_CM * cm
        margin_x = (canvas_width - draw_area_size) / 2
        margin_y = (canvas_height - draw_area_size) / 2

        self.canvas.setFont("Helvetica-Bold", 12)
        self.canvas.drawCentredString(
            canvas_width / 2, margin_y + draw_area_size + 10, "Front"
        )

        self.canvas.setFont("Helvetica", 10)
        text_y_start = margin_y - 20
        self.canvas.drawString(margin_x, text_y_start, f"Title: {title}")
        self.canvas.drawString(margin_x, text_y_start - 15, f"Inst: {inst}")
        self.canvas.drawString(
            margin_x, text_y_start - 30, f"Total Beats: {total_beats}"
        )

    def _draw_grid(self, step: int = 1):
        half_grid = GRID_UNITS // 2
        self.canvas.setStrokeColor(colors.lightgrey)
        self.canvas.setLineWidth(0.1)
        for i in range(-half_grid, half_grid + 1, step):
            if i == 0:
                continue
            self.canvas.line(-half_grid, i, half_grid, i)
            self.canvas.line(i, -half_grid, i, half_grid)

        self.canvas.setStrokeColor(colors.grey)
        self.canvas.setLineWidth(0.1)
        self.canvas.line(-half_grid, 0, half_grid, 0)
        self.canvas.line(0, -half_grid, 0, half_grid)
        self.canvas.rect(-16, -16, 32, 32, stroke=1, fill=0)
        self.canvas.rect(-24, -24, 48, 48, stroke=1, fill=0)

        self.canvas.setStrokeColor(colors.black)
        self.canvas.setLineWidth(0.1)
        marker_step = 8
        start_point = -(half_grid // marker_step) * marker_step
        for x in range(start_point, half_grid + 1, marker_step):
            for y in range(start_point, half_grid + 1, marker_step):
                if x == 0 and y == 0:
                    continue
                self.canvas.line(x - 0.5, y, x + 0.5, y)
                self.canvas.line(x, y - 0.5, x, y + 0.5)

    def _draw_trajectory(self):
        timeline = self.data["timeline"]
        moving_timeline = [item for item in timeline if item["cmd"] != "SET"]
        if not moving_timeline:
            return

        start_pos = timeline[0]["position"]
        self.canvas.setStrokeColor(colors.black)
        self.canvas.setLineWidth(0.15)
        current_pos = start_pos

        for item in moving_timeline:
            next_pos = item["position"]
            if "arc" in item and item["arc"]:
                arc = item["arc"]
                cx, cy = arc["center"]
                radius = arc["radius"]
                start_angle_rl = 90 - arc["start_angle"]
                extent_rl = -arc["extent"]
                self.canvas.arc(
                    cx - radius,
                    cy - radius,
                    cx + radius,
                    cy + radius,
                    startAng=start_angle_rl,
                    extent=extent_rl,
                )
            else:
                self.canvas.line(
                    current_pos[0], current_pos[1], next_pos[0], next_pos[1]
                )
            current_pos = next_pos

    def _draw_points(self):
        self.canvas.setFillColor(colors.black)
        for item in self.data["timeline"]:
            if item["cmd"] == "SET":
                continue
            x, y = item["position"]
            self.canvas.circle(x, y, 0.2, stroke=0, fill=1)


def main():
    try:
        commands = conte.read_commands_from_file("drill.txt")
        processed_data = conte.process_commands(commands)

        if processed_data:
            visualizer = PDFVisualizer(processed_data, OUTPUT_FILENAME)
            visualizer.generate_pdf()

    except FileNotFoundError:
        print("Error: drill.txt not found.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


if __name__ == "__main__":
    main()
