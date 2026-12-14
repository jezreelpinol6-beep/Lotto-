import asyncio
import math
import os
import random
import edge_tts
import numpy as np
from moviepy.editor import AudioFileClip, VideoClip
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 1080, 1920
FPS = 30
VOICE = "en-PH-JamesNeural"  # Filipino English male broadcaster voice (or "en-PH-RosaNeural")


async def generate_voiceover(script_text: str, audio_path: str):
    communicate = edge_tts.Communicate(script_text, VOICE, rate="+8%")
    await communicate.save(audio_path)


def build_announcer_script(draw_time: str, date_str: str, games: dict) -> str:
    lines = [f"Official PCSO Lotto results for {date_str}, {draw_time} draw."]
    for game_name, nums in games.items():
        spoken_nums = ", ".join(nums)
        lines.append(f"For {game_name}, the winning numbers are: {spoken_nums}.")
    lines.append("Like, comment your lucky combination, and subscribe for daily updates!")
    return " ".join(lines)


def create_full_draw_video(
    draw_time="9:00 PM",
    date_str="December 14, 2026",
    games=None,
    out_file="pcso_draw_short.mp4",
):
    if games is None:
        # Example 9:00 PM full lineup (automatically adapts for 2PM/5PM with fewer games)
        games = {
            "2D LOTTO (EZ2)": ["14", "28"],
            "3D LOTTO (SWERTRES)": ["7", "2", "9"],
            "4D LOTTO": ["3", "8", "1", "5"],
            "6D LOTTO": ["4", "0", "9", "2", "7", "1"],
            "MEGA LOTTO 6/45": ["08", "14", "23", "31", "39", "44"],
        }

    # 1. Generate Voiceover Audio
    audio_path = "announcer.mp3"
    script_text = build_announcer_script(draw_time, date_str, games)
    asyncio.run(generate_voiceover(script_text, audio_path))

    voice_clip = AudioFileClip(audio_path)
    duration = max(9.0, math.ceil(voice_clip.duration + 0.8))

    # 2. Pre-seed tumbling balls inside the glass chamber
    random.seed(hash(date_str + draw_time))
    chamber_balls = [
        {
            "x": random.randint(230, 850),
            "y": random.randint(430, 740),
            "vx": random.choice([-15, -12, 12, 15]),
            "vy": random.choice([-15, -12, 12, 15]),
            "num": f"{random.randint(1, 58):02d}",
            "color": random.choice(["#facc15", "#38bdf8", "#f87171", "#4ade80", "#c084fc"]),
        }
        for _ in range(16)
    ]

    game_items = list(games.items())
    num_games = len(game_items)
    # Compact chamber slightly on 9PM draws so all 4-5 games fit comfortably
    chamber_bottom = 730 if num_games >= 4 else 920

    def make_frame(t):
        img = Image.new("RGB", (WIDTH, HEIGHT), "#060913")
        draw = ImageDraw.Draw(img)

        # TV Chassis & Screen
        draw.rounded_rectangle([36, 50, WIDTH - 36, HEIGHT - 110], radius=50, fill="#161e31", outline="#334155", width=10)
        draw.rounded_rectangle([68, 82, WIDTH - 68, HEIGHT - 150], radius=34, fill="#0b132b", outline="#3b82f6", width=5)

        # Channel Banner
        draw.rounded_rectangle([96, 108, WIDTH - 96, 240], radius=22, fill="#b91c1c", outline="#fca5a5", width=3)
        draw.text((WIDTH // 2, 152), "COSMICKHZ LOTTO TV", fill="#ffffff", anchor="mm", font_size=46)
        draw.text((WIDTH // 2, 205), f"PCSO ALL DRAWS • {date_str.upper()}", fill="#fde047", anchor="mm", font_size=26)

        # Live Broadcast & Voice Indicator Bar
        draw.rounded_rectangle([96, 256, WIDTH - 96, 318], radius=14, fill="#0f172a")
        if int(t * 2) % 2 == 0:
            draw.ellipse([122, 276, 144, 298], fill="#ef4444")
        draw.text((160, 287), f"ON AIR: {draw_time} DRAW", fill="#f8fafc", anchor="lm", font_size=26)
        # Animated soundwave bars showing the machine is speaking
        for bar_i in range(5):
            bar_h = int(10 + 14 * abs(math.sin(t * 14 + bar_i)))
            bx0 = WIDTH - 210 + bar_i * 18
            draw.rounded_rectangle([bx0, 287 - bar_h, bx0 + 10, 287 + bar_h], radius=4, fill="#38bdf8")

        # Glass Draw Chamber
        draw.rounded_rectangle([120, 336, WIDTH - 120, chamber_bottom], radius=140, fill="#0f1e3d", outline="#60a5fa", width=5)
        draw.text((WIDTH // 2, 375), "AUTOMATED PCSO DRAW CHAMBER", fill="#93c5fd", anchor="mm", font_size=23)

        chamber_h = chamber_bottom - 420
        for b in chamber_balls:
            bx = int(b["x"] + b["vx"] * t * 30)
            by = int(b["y"] + b["vy"] * t * 30)
            bx = 200 + abs(((bx - 200) % 1360) - 680)
            by = 415 + abs(((by - 415) % (chamber_h * 2)) - chamber_h)
            draw.ellipse([bx - 30, by - 30, bx + 30, by + 30], fill=b["color"], outline="#ffffff", width=2)
            draw.text((bx, by), b["num"], fill="#090e1a", anchor="mm", font_size=24)

        # Dynamic Result Trays for All Games in This Draw
        tray_top = chamber_bottom + 20
        tray_bottom_limit = 1525
        available_h = tray_bottom_limit - tray_top
        card_gap = 12
        card_h = (available_h - card_gap * (num_games - 1)) // num_games

        palette = ["#facc15", "#38bdf8", "#4ade80", "#f472b6", "#fb923c"]

        for g_idx, (game_name, nums) in enumerate(game_items):
            y0 = tray_top + g_idx * (card_h + card_gap)
            y1 = y0 + card_h
            accent = palette[g_idx % len(palette)]

            draw.rounded_rectangle([105, y0, WIDTH - 105, y1], radius=20, fill="#1e293b", outline=accent, width=3)
            draw.text((WIDTH // 2, y0 + 26), f"{draw_time} • {game_name}", fill=accent, anchor="mm", font_size=26)

            count = len(nums)
            ball_r = min(46, int((WIDTH - 280) / (count * 2.4)))
            spacing = ball_r * 2 + 18
            start_x = (WIDTH - (spacing * (count - 1))) // 2
            cy = y0 + (card_h // 2) + 14

            for n_idx, val in enumerate(nums):
                reveal_t = 0.8 + g_idx * 1.1 + n_idx * 0.25
                if t >= reveal_t:
                    cx = start_x + n_idx * spacing
                    draw.ellipse([cx - ball_r, cy - ball_r, cx + ball_r, cy + ball_r], fill=accent, outline="#ffffff", width=3)
                    draw.text((cx, cy), val, fill="#090e1a", anchor="mm", font_size=int(ball_r * 0.95))

        # Like, Comment & Subscribe Bar
        pulse = int(5 * math.sin(t * 6))
        draw.rounded_rectangle([105, 1545, WIDTH - 105, 1690], radius=22, fill="#0f172a", outline="#475569", width=3)
        draw.rounded_rectangle([130, 1575, 365, 1660], radius=38, fill="#1e293b")
        draw.text((247, 1617), "LIKE", fill="#ffffff", anchor="mm", font_size=28)

        draw.rounded_rectangle([385, 1575, 650, 1660], radius=38, fill="#1e293b")
        draw.text((517, 1617), "COMMENT", fill="#ffffff", anchor="mm", font_size=28)

        draw.rounded_rectangle([670 - pulse, 1575 - pulse, 945 + pulse, 1660 + pulse], radius=38, fill="#dc2626")
        draw.text((807, 1617), "SUBSCRIBE", fill="#ffffff", anchor="mm", font_size=28)

        draw.text((WIDTH // 2, HEIGHT - 78), "COSMICKHZ • AUTOMATED BROADCAST", fill="#64748b", anchor="mm", font_size=22)

        return np.array(img)

    video = VideoClip(make_frame, duration=duration).set_audio(voice_clip)
    video.write_videofile(out_file, fps=FPS, codec="libx264", audio_codec="aac", logger=None)


if __name__ == "__main__":
    create_full_draw_video()
