import math  
from typing import List, Tuple, Dict  
import re  
  
# === 定数 ===  
STEP_UNIT = 1  
DEFAULT_ORIENTATION = 0  # 正面：+Y方向  
  
  
# === 状態クラス ===  
class MarchingState:  
    def __init__(self):  
        self.x = 0  
        self.y = 0  
        self.angle_deg = DEFAULT_ORIENTATION  
        self.timeline = []  
        self.title = None  
        self.instrument = None  
        self.title_set = False  
        self.instrument_set = False  
  
    def current_pos(self):  
        return (self.x, self.y)  
  
    def forward_vector(self):  
        rad = math.radians(self.angle_deg)  
        return (math.sin(rad), math.cos(rad))  # 0°=+Y  
  
    def rotate(self, delta_deg: float):  
        self.angle_deg = (self.angle_deg + delta_deg) % 360  
  
    def move_forward(self, beats: int):  
        for b in split_into_4_beats(beats):  
            vec = self.forward_vector()  
            self.x += vec[0] * b * STEP_UNIT  
            self.y += vec[1] * b * STEP_UNIT  
            self._log("FM", b)  
  
    def rear_march(self, beats: int):  
        for b in split_into_4_beats(beats):  
            vec = self.forward_vector()  
            self.x -= vec[0] * b * STEP_UNIT  
            self.y -= vec[1] * b * STEP_UNIT  
            self._log("RM", b)  
  
    def halt(self, beats: int):  
        for b in split_into_4_beats(beats):  
            self._log("H", b)  
  
    def mark_time(self, beats: int):  
        for b in split_into_4_beats(beats):  
            self._log("MT", b)  
  
    def mark_time_pivot(self, direction: str, degrees: int, beats: int):  
        if beats == 0:  
            delta = -degrees if direction == "L" else degrees  
            self.rotate(delta)  
            self._log(f"{direction}MTP", 0)  
            return  
  
        delta = -degrees if direction == "L" else degrees  
        for b in split_into_4_beats(beats):  
            step_angle = delta * (b / beats)  
            self.rotate(step_angle)  
            self._log(f"{direction}MTP", b)  
  
    def side_march(self, direction: str, beats: int):  
        dir_sign = 1 if direction == "R" else -1  
        rad = math.radians(self.angle_deg + dir_sign * 90)  
        side_vec = (math.sin(rad), math.cos(rad))  
  
        for b in split_into_4_beats(beats):  
            self.x += side_vec[0] * b * STEP_UNIT  
            self.y += side_vec[1] * b * STEP_UNIT  
            self._log(f"{direction}SM", b)  
  
    def move_mm(self, beats: int, dx: int, dy: int):  
        rad = math.radians(self.angle_deg)  
        for b in split_into_4_beats(beats):  
            scale = b / beats  
            global_dx = dx * math.cos(rad) - dy * math.sin(rad)  
            global_dy = dx * math.sin(rad) + dy * math.cos(rad)  
            self.x += global_dx * STEP_UNIT * scale  
            self.y += global_dy * STEP_UNIT * scale  
            self._log("MM", b)  
  
    def arc_pivot(self, radius: int, direction: str, degrees: int, beats: int):  
        dir_sign = 1 if direction == "R" else -1  
        angle_per_beat = degrees / beats  
        rad = math.radians(self.angle_deg + dir_sign * 90)  
        cx = self.x + math.sin(rad) * radius  
        cy = self.y + math.cos(rad) * radius  
        current_angle_from_center = math.degrees(math.atan2(self.x - cx, self.y - cy))  
  
        for b in split_into_4_beats(beats):  
            angle_extent = dir_sign * angle_per_beat * b  
            arc_info = {  
                "center": (round(cx, 2), round(cy, 2)),  
                "radius": radius,  
                "start_angle": round(current_angle_from_center, 2),  
                "extent": round(angle_extent, 2),  
            }  
            end_angle = current_angle_from_center + angle_extent  
            rad_end = math.radians(end_angle)  
            self.x = cx + radius * math.sin(rad_end)  
            self.y = cy + radius * math.cos(rad_end)  
            self.angle_deg = (self.angle_deg + angle_extent) % 360  
            self._log(f"{radius}{direction}P", b, arc_details=arc_info)  
            current_angle_from_center = end_angle  
  
    def _log(self, cmd, beats, arc_details=None):  
        entry = {  
            "cmd": cmd,  
            "beats": beats,  
            "position": (round(self.x, 2), round(self.y, 2)),  
            "angle": round(self.angle_deg % 360, 2),  
        }  
        if arc_details:  
            entry["arc"] = arc_details  
        self.timeline.append(entry)  
  
  
# === 分割関数 ===  
def split_into_4_beats(total_beats: int) -> List[int]:  
    if total_beats == 0:  
        return [0]  
    result = []  
    while total_beats >= 4:  
        result.append(4)  
        total_beats -= 4  
    if total_beats > 0:  
        result.append(total_beats)  
    return result  
  
  
# === コマンドパーサ ===  
class CommandParser:  
    def __init__(self, state: MarchingState):  
        self.state = state  
        self.has_start_pos = [False]  
        self.COMMAND_MAP = [  
            (re.compile(r"^Title:(.*)"), self._handle_title),  
            (re.compile(r"^Inst:(.*)"), self._handle_inst),  
            (re.compile(r"^S\s+(-?\d+)\s+(-?\d+)"), self._handle_start),  
            (re.compile(r"^H(\d+)"), lambda b: self.state.halt(int(b))),  
            (re.compile(r"^MT(\d+)"), lambda b: self.state.mark_time(int(b))),  
            (re.compile(r"^FM(\d+)"), lambda b: self.state.move_forward(int(b))),  
            (re.compile(r"^RM(\d+)"), lambda b: self.state.rear_march(int(b))),  
            (re.compile(r"^MM(\d+)\s+to\s+(-?\d+)\s+(-?\d+)"), self._handle_move_mm),  
            (re.compile(r"^([LR])MTP(\d+)°(\d+)"), self._handle_mark_time_pivot),  
            (re.compile(r"^([LR])S[LM](\d+)"), self._handle_side_march),  
            (re.compile(r"^(\d+)([RL])P(\d+)°(\d+)"), self._handle_arc_pivot),  
        ]  
  
    def parse_line(self, line: str, line_num: int):  
        line = line.strip()  
        if not line or line.startswith("#"):  
            return  
  
        for pattern, handler in self.COMMAND_MAP:  
            match = pattern.match(line)  
            if match:  
                try:  
                    handler(*match.groups())  
                    return  
                except (ValueError, IndexError) as e:  
                    print(f"Error at line {line_num}: Invalid value in command '{line}'. Error: {e}")  
                    raise  
                except Exception as e:  
                    print(f"Error at line {line_num}: An unexpected error occurred for command '{line}'. Error: {e}")  
                    raise  
  
        print(f"Warning: Unknown command format at line {line_num}: '{line}'")  
  
    def _handle_title(self, title: str):  
        if self.state.title_set:  
            raise ValueError("Multiple Title definitions found.")  
        self.state.title = title.strip()  
        self.state.title_set = True  
  
    def _handle_inst(self, instrument: str):  
        if self.state.instrument_set:  
            raise ValueError("Multiple Instrument definitions found.")  
        self.state.instrument = instrument.strip()  
        self.state.instrument_set = True  
  
    def _handle_start(self, x: str, y: str):  
        self.state.x = int(x)  
        self.state.y = int(y)  
        self.state._log("SET", 0)  
        self.has_start_pos[0] = True  
  
    def _handle_move_mm(self, beats: str, dx: str, dy: str):  
        self.state.move_mm(int(beats), int(dx), int(dy))  
  
    def _handle_mark_time_pivot(self, direction: str, degrees: str, beats: str):  
        self.state.mark_time_pivot(direction, int(degrees), int(beats))  
  
    def _handle_side_march(self, direction: str, beats: str):  
        self.state.side_march(direction, int(beats))  
  
    def _handle_arc_pivot(self, radius: str, direction: str, degrees: str, beats: str):  
        self.state.arc_pivot(int(radius), direction, int(degrees), int(beats))  
  
  
# === 実行関数 ===  
def process_commands(command_lines: List[str]) -> Dict:  
    state = MarchingState()  
    parser = CommandParser(state)  
    for i, line in enumerate(command_lines):  
        try:  
            parser.parse_line(line, i + 1)  
        except (ValueError, IndexError):  
            return None  
  
    if not parser.has_start_pos[0]:  
        print("Warning: No starting position (S command) was set in drill.txt.")  
    if not state.title_set:  
        print("Warning: Title was not set in drill.txt.")  
    if not state.instrument_set:  
        print("Warning: Instrument was not set in drill.txt.")  
  
    total_beats = sum(item['beats'] for item in state.timeline if item['cmd'] != 'SET')  
  
    return {  
        "timeline": state.timeline,  
        "title": state.title,  
        "instrument": state.instrument,  
        "total_beats": total_beats,  
    }  
  
  
def read_commands_from_file(filename: str) -> List[str]:  
    with open(filename, "r", encoding="utf-8") as f:  
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]  
  
  
# === テスト ===  
if __name__ == "__main__":  
    commands = read_commands_from_file("drill.txt")  
    processed_data = process_commands(commands)  
  
    if processed_data:  
        print(f"Title: {processed_data.get('title', 'N/A')}")  
        print(f"Instrument: {processed_data.get('instrument', 'N/A')}")  
        print(f"Total Beats: {processed_data.get('total_beats', 0)}")  
  
        for i, segment in enumerate(processed_data["timeline"]):  
            print(  
                f"[{i+1:02}] 拍数: {segment['beats']} | Cmd: {segment['cmd']:6} | 座標: {segment['position']} | 向き: {segment['angle']}°"  
            )