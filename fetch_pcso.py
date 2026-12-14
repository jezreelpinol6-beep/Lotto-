
import datetime
import re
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

def parse_inquirer_daily(html: str, draw_time: str):
    soup = BeautifulSoup(html, "html.parser")
    games = {}
    slot_tag = draw_time.replace(":00 ", "")  # "2PM", "5PM", "9PM"

    for row in soup.select("table tr"):
        cols = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        if len(cols) < 2:
            continue

        game_title = cols[0].upper()
        combo = cols[1]
        if "AWAITING" in combo.upper() or "TBA" in combo.upper():
            continue

        nums = re.findall(r"\d+", combo)
        if not nums:
            continue

        if ("2D" in game_title or "EZ2" in game_title) and (slot_tag in game_title or len(nums) == 2):
            if slot_tag in game_title or "2D LOTTO (EZ2)" not in games:
                games["2D LOTTO (EZ2)"] = nums[:2]
        elif ("3D" in game_title or "SWERTRES" in game_title) and (slot_tag in game_title or len(nums) == 3):
            if slot_tag in game_title or "3D LOTTO (SWERTRES)" not in games:
                games["3D LOTTO (SWERTRES)"] = nums[:3]
        elif draw_time == "9:00 PM":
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

def parse_lottopcso_digit_page(html: str, draw_time: str, expected_len: int):
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.select("table tr"):
        cols = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        if len(cols) < 2:
            continue
        time_col = cols[0].upper().replace(" ", "")
        target_1 = draw_time.upper().replace(" ", "")       # "5:00PM"
        target_2 = draw_time.replace(":00 ", "").upper()    # "5PM"
        if target_1 in time_col or target_2 in time_col:
            combo = cols[1]
            if "STAND BY" in combo.upper() or "TBA" in combo.upper():
                return None
            nums = re.findall(r"\d+", combo)
            if len(nums) >= expected_len:
                return nums[:expected_len]
    return None

def fetch_latest_pcso_results(draw_time: str, now: datetime.datetime):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    }
    month_slug = now.strftime("%B").lower()
    day_num = now.day
    year_num = now.year
    games = {}

    # 1. Primary source: Inquirer daily PCSO results page
    inq_url = "".join([
        "https://", "www.inquirer.net", "/lotto-results/",
        f"{month_slug}-{day_num}-{year_num}"
    ])
    try:
        resp = requests.get(inq_url, headers=headers, timeout=15)
        print(f"Checked {inq_url} -> HTTP {resp.status_code}")
        if resp.status_code == 200:
            games.update(parse_inquirer_daily(resp.text, draw_time))
    except Exception as e:
        print(f"Inquirer fetch warning: {e}")

    # 2. Backup source: LottoPCSO dedicated daily 2D & 3D pages
    ez2_url = "".join([
        "https://", "www.lottopcso.com", "/ez2-2d-lotto-results-today-",
        f"{month_slug}-{day_num}-{year_num}-2pm-5pm-9pm-draw/"
    ])
    swer_url = "".join([
        "https://", "www.lottopcso.com", "/swertres-3d-lotto-results-today-",
        f"{month_slug}-{day_num}-{year_num}-2pm-5pm-9pm-draw/"
    ])

    for label, url, count in [
        ("2D LOTTO (EZ2)", ez2_url, 2),
        ("3D LOTTO (SWERTRES)", swer_url, 3),
    ]:
        if label in games:
            continue
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            print(f"Checked {url} -> HTTP {resp.status_code}")
            if resp.status_code == 200:
                nums = parse_lottopcso_digit_page(resp.text, draw_time, count)
                if nums:
                    games[label] = nums
        except Exception as e:
            print(f"LottoPCSO fetch warning ({label}): {e}")

    # Keep 2D listed above 3D on screen
    ordered_games = {}
    for key in ["2D LOTTO (EZ2)", "3D LOTTO (SWERTRES)"]:
        if key in games:
            ordered_games[key] = games[key]
    for key, val in games.items():
        if key not in ordered_games:
            ordered_games[key] = val

    if ordered_games:
        print("Scraped live games:", ordered_games)
        return ordered_games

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
