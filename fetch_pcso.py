import datetime
import re
import requests
from bs4 import BeautifulSoup
from render_draw import create_full_draw_video

# Uses Philippine Standard Time (UTC+8)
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

def parse_rows_from_html(html: str, draw_time: str, now: datetime.datetime):
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("table tr")
    games = {}

    # Support both "12/14/2026" and "December 14, 2026"
    date_slash_no_pad = now.strftime("%-m/%-d/%Y")
    date_slash_pad = now.strftime("%m/%d/%Y")
    date_long = now.strftime("%B %-d, %Y")
    date_long_pad = now.strftime("%B %d, %Y")
    valid_dates = {date_slash_no_pad, date_slash_pad, date_long, date_long_pad}

    slot_tag = draw_time.replace(":00 ", "")  # "2PM", "5PM", or "9PM"

    for row in rows:
        cols = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        if len(cols) < 3:
            continue

        row_text = " | ".join(cols)
        if not any(d in row_text for d in valid_dates):
            continue

        game_title = cols[0].upper()
        combo = cols[1]
        nums = re.findall(r"\d+", combo)
        if not nums:
            continue

        # 2D & 3D draws (slot-specific)
        if slot_tag in game_title or draw_time in game_title:
            if "2D" in game_title or "EZ2" in game_title:
                games["2D LOTTO (EZ2)"] = nums[:2]
            elif "3D" in game_title or "SWERTRES" in game_title:
                games["3D LOTTO (SWERTRES)"] = nums[:3]

        # Evening-only major draws (9:00 PM)
        if draw_time == "9:00 PM":
            if "4D" in game_title:
                games["4D LOTTO"] = nums[:4]
            elif "6D" in game_title:
                games["6D LOTTO"] = nums[:6]
            elif "6/58" in game_title:
                games["ULTRA LOTTO 6/58"] = nums[:6]
            elif "6/55" in game_title:
                games["GRAND LOTTO 6/55"] = nums[:6]
            elif "6/49" in game_title:
                games["SUPER LOTTO 6/49"] = nums[:6]
            elif "6/45" in game_title:
                games["MEGA LOTTO 6/45"] = nums[:6]
            elif "6/42" in game_title:
                games["LOTTO 6/42"] = nums[:6]

    return games

def fetch_latest_pcso_results(draw_time: str, now: datetime.datetime):
    sources = [
        "https://pcso.gov.ph",
        "https://lottopcso.com",
        "https://pcsolottoresult.com",
    ]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    for url in sources:
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            print(f"Checked {url} -> HTTP {resp.status_code}")
            if resp.status_code != 200:
                continue

            games = parse_rows_from_html(resp.text, draw_time, now)
            if games:
                print("Scraped live games:", games)
                return games
        except Exception as e:
            print(f"Fetch warning on {url}: {e}")

    print("WARNING: No live games matched; falling back to sample numbers.")
    return None

if __name__ == "__main__":
    draw_time, now = get_current_draw_slot()
    date_formatted = now.strftime("%B %d, %Y")
    games = fetch_latest_pcso_results(draw_time, now)
    create_full_draw_video(
        draw_time=draw_time,
        date_str=date_formatted,
        games=games,
        out_file="pcso_draw_short.mp4",
    )
