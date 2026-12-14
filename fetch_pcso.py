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

def fetch_latest_pcso_results(draw_time: str, now: datetime.datetime):
    """
    Scrapes the latest PCSO draw results from standard public PCSO result mirrors
    and formats them for render_draw.py.
    """
    url = "https://pcso.gov.ph"
    headers = {"User-Agent": "Mozilla/5.0"}
    games = {}

    try:
        resp = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = soup.select("table tr")

        today_str = now.strftime("%-m/%-d/%Y")
        for row in rows[1:]:
            cols = [c.get_text(strip=True) for c in row.find_all("td")]
            if len(cols) >= 3:
                game_title = cols[0].upper()
                combo = cols[1]
                draw_date = cols[2]

                if today_str not in draw_date:
                    continue

                nums = re.findall(r"\d+", combo)
                if not nums:
                    continue

                if draw_time == "2:00 PM" and "2PM" in game_title:
                    if "2D" in game_title or "EZ2" in game_title:
                        games["2D LOTTO (EZ2)"] = nums[:2]
                    elif "3D" in game_title or "SWERTRES" in game_title:
                        games["3D LOTTO (SWERTRES)"] = nums[:3]
                elif draw_time == "5:00 PM" and "5PM" in game_title:
                    if "2D" in game_title or "EZ2" in game_title:
                        games["2D LOTTO (EZ2)"] = nums[:2]
                    elif "3D" in game_title or "SWERTRES" in game_title:
                        games["3D LOTTO (SWERTRES)"] = nums[:3]
                elif draw_time == "9:00 PM" and ("9PM" in game_title or "LOTTO 6/" in game_title or "4D" in game_title or "6D" in game_title):
                    if "2D" in game_title or "EZ2" in game_title:
                        games["2D LOTTO (EZ2)"] = nums[:2]
                    elif "3D" in game_title or "SWERTRES" in game_title:
                        games["3D LOTTO (SWERTRES)"] = nums[:3]
                    elif "4D" in game_title:
                        games["4D LOTTO"] = nums[:4]
                    elif "6D" in game_title:
                        games["6D LOTTO"] = nums[:6]
                    elif "6/" in game_title:
                        games[game_title] = nums[:6]
    except Exception as e:
        print(f"Fetch warning: {e}")

    return games

if __name__ == "__main__":
    draw_time, now = get_current_draw_slot()
    date_formatted = now.strftime("%B %d, %Y")
    games = fetch_latest_pcso_results(draw_time, now)

    if not games:
        print(f"No live results parsed yet for {draw_time}; using fallback test sample.")
        games = None

    create_full_draw_video(
        draw_time=draw_time,
        date_str=date_formatted,
        games=games,
        out_file="pcso_draw_short.mp4",
    )
    print("Generated pcso_draw_short.mp4 successfully!")
