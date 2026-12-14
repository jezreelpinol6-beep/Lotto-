import datetime
import re
import urllib.parse
import requests
from bs4 import BeautifulSoup
from render_draw import create_full_draw_video

PHT = datetime.timezone(datetime.timedelta(hours=8))

def get_current_draw_slot():
    now = datetime.datetime.now(PHT)
    hour = now.hour
    if hour < 16:
        return "2:00 PM", now
    elif hour < 20:
        return "5:00 PM", now
    else:
        return "9:00 PM", now

def fetch_via_search_snippets(draw_time: str, now: datetime.datetime):
    date_str = now.strftime("%B %d, %Y")
    slot_short = draw_time.replace(":00 ", "")  # "2PM", "5PM", or "9PM"
    query = f"PCSO lotto result {date_str} {slot_short} 2D 3D Swertres EZ2"
    encoded_q = urllib.parse.quote_plus(query)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    }

    search_endpoints = [
        ("https://", "https://duckduckgo.com", "/html/?q=", encoded_q),
        ("https://", "https://bing.com", "/search?q=", encoded_q),
    ]

    full_text = ""
    for parts in search_endpoints:
        url = "".join(parts)
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            print(f"Search status: HTTP {resp.status_code}")
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                full_text += "\n" + soup.get_text(" ", strip=True)
        except Exception as e:
            print(f"Search warning: {e}")

    games = {}

    # Match 2D / EZ2 for the active time slot (e.g., "5PM: 31-12" or "5:00 PM 31 - 12")
    ez2_patterns = [
        rf"(?:2D|EZ2)[^\d]{{0,35}}{slot_short}[^\d]{{0,20}}(\d{{1,2}})\s*[-–]\s*(\d{{1,2}})",
        rf"{slot_short}[^\d]{{0,25}}(?:2D|EZ2)[^\d]{{0,20}}(\d{{1,2}})\s*[-–]\s*(\d{{1,2}})",
    ]
    for pat in ez2_patterns:
        m = re.search(pat, full_text, re.IGNORECASE)
        if m:
            games["2D LOTTO (EZ2)"] = [m.group(1).zfill(2), m.group(2).zfill(2)]
            break

    # Match 3D / Swertres for the active time slot (e.g., "5PM: 9-4-8")
    swer_patterns = [
        rf"(?:3D|SWERTRES)[^\d]{{0,35}}{slot_short}[^\d]{{0,20}}(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)",
        rf"{slot_short}[^\d]{{0,25}}(?:3D|SWERTRES)[^\d]{{0,20}}(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)",
    ]
    for pat in swer_patterns:
        m = re.search(pat, full_text, re.IGNORECASE)
        if m:
            games["3D LOTTO (SWERTRES)"] = [m.group(1), m.group(2), m.group(3)]
            break

    # 9:00 PM major games
    if draw_time == "9:00 PM":
        major_rules = [
            ("4D LOTTO", r"4D[^\d]{0,25}(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)", 4),
            ("6D LOTTO", r"6D[^\d]{0,25}(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)\s*[-–]\s*(\d)", 6),
            ("ULTRA LOTTO 6/58", r"6/58[^\d]{0,25}(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})", 6),
            ("GRAND LOTTO 6/55", r"6/55[^\d]{0,25}(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})", 6),
            ("SUPER LOTTO 6/49", r"6/49[^\d]{0,25}(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})", 6),
            ("MEGA LOTTO 6/45", r"6/45[^\d]{0,25}(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})", 6),
            ("LOTTO 6/42", r"6/42[^\d]{0,25}(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})\s*[-–]\s*(\d{1,2})", 6),
        ]
        for label, pat, count in major_rules:
            m = re.search(pat, full_text, re.IGNORECASE)
            if m:
                games[label] = [m.group(i).zfill(2) if count == 6 and "/" in label else m.group(i) for i in range(1, count + 1)]

    if games:
        print("Scraped live games:", games)
        return games

    print("WARNING: No live games matched; falling back to sample numbers.")
    return None

if __name__ == "__main__":
    draw_time, now = get_current_draw_slot()
    date_formatted = now.strftime("%B %d, %Y")
    games = fetch_via_search_snippets(draw_time, now)
    create_full_draw_video(
        draw_time=draw_time,
        date_str=date_formatted,
        games=games,
        out_file="pcso_draw_short.mp4",
    )
