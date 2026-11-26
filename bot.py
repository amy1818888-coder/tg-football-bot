from datetime import datetime
import json
import os
from curl_cffi import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HISTORY_FILE = "sent_matches.json"
BASE_URL = "https://sofascore.com"

HEADERS = {
    "Accept": "*/*",
    "Referer": "https://sofascore.com",
}


def load_sent_matches():
  if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
      return json.load(f)
  return []


def save_sent_matches(match_ids):
  with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(match_ids[-500:], f)


def get_match_details(event_id):
  inc_url = f"{BASE_URL}/event/{event_id}/incidents"
  inc_res = requests.get(
      inc_url, headers=HEADERS, impersonate="chrome", timeout=10
  ).json()

  stat_url = f"{BASE_URL}/event/{event_id}/statistics"
  stat_res = requests.get(
      stat_url, headers=HEADERS, impersonate="chrome", timeout=10
  ).json()

  return inc_res.get("incidents", []), stat_res.get("statistics", [])


def parse_and_format(event, incidents, statistics):
  league = event["tournament"]["name"]
  home_team = event["homeTeam"]["name"]
  away_team = event["awayTeam"]["name"]
  home_score = event["homeScore"].get("current", 0)
  away_score = event["awayScore"].get("current", 0)
  ht_home = event["homeScore"].get("period1", 0)
  ht_away = event["awayScore"].get("period1", 0)

  home_goals, away_goals = [], []
  home_yellow, away_yellow, home_red, away_red = 0, 0, 0, 0

  for inc in reversed(incidents):
    inc_type = inc.get("incidentType")
    is_home = inc.get("isHome", True)
    time_str = f"{inc.get('time', '')}'"

    if inc_type == "goal":
      player = inc.get("player", {}).get("shortName", "未知球員")
      jersey = inc.get("player", {}).get("jerseyNumber", "")
      jersey_str = f" #{jersey}" if jersey else ""

      note = ""
      if inc.get("incidentClass") == "penalty":
        note = " (十二碼)"
      elif inc.get("incidentClass") == "ownGoal":
        note = " (烏龍球)"
      elif inc.get("assist1"):
        assist_name = inc["assist1"].get("shortName", "")
        if assist_name:
          note = f" (助攻：{assist_name})"

      goal_line = f"{player}{jersey_str} {time_str}{note}"
      if is_home:
        home_goals.append(goal_line)
      else:
        away_goals.append(goal_line)

    elif inc_type == "card":
      card_class = inc.get("incidentClass")
      if card_class == "yellow":
        if is_home:
          home_yellow += 1
        else:
          away_yellow += 1
      elif card_class in ["red", "yellowRed"]:
        if is_home:
          home_red += 1
        else:
          away_red += 1

  ft_corners_h, ft_corners_a = 0, 0
  ht_corners_h, ht_corners_a = 0, 0

  for period_data in statistics:
    period = period_data.get("period")
    for group in period_data.get("groups", []):
      for item in group.get("statisticsItems", []):
        if item.get("name") == "Corner kicks":
          if period == "ALL":
            ft_corners_h = item.get("home", 0)
            ft_corners_a = item.get("away", 0)
          elif period == "1ST":
            ht_corners_h = item.get("home", 0)
            ht_corners_a = item.get("away", 0)

  home_goals_text = "\n".join(home_goals) if home_goals else "無入球"
  away_goals_text = "\n".join(away_goals) if away_goals else "無入球"

  msg = f"""🏁 <b>完場</b>
🟢 {league}
{home_team} <b>{home_score} : {away_score}</b> {away_team}

⚽ {home_team}
{home_goals_text}

⚽ {away_team}
{away_goals_text}

🚩 角球 {ft_corners_h} : {ft_corners_a}
🟨 黃牌 {home_yellow}:{away_yellow}   🟥 紅牌 {home_red}:{away_red}
半場：{ht_home}:{ht_away} ｜ 角球 {ht_corners_h}:{ht_corners_a} ｜ 🟨 {home_yellow}:{away_yellow} 🟥 {home_red}:{away_red}"""
  return msg


def send_telegram(text):
  tg_url = "https://telegram.org" + str(BOT_TOKEN) + "/sendMessage"
  payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
  requests.post(tg_url, json=payload, timeout=10)


def main():
  today = datetime.utcnow().strftime("%Y-%m-%d")
  url = f"{BASE_URL}/sport/football/scheduled-events/{today}"
  res = requests.get(url, headers=HEADERS, impersonate="chrome", timeout=15)

  if res.status_code != 200:
    print("無法獲取賽事列表:", res.status_code)
    return

  events = res.json().get("events", [])
  sent_ids = load_sent_matches()
  new_sent = False

  TARGET_LEAGUES = [
      "Premier League",
      "LaLiga",
      "Serie A",
      "Bundesliga",
      "Ligue 1",
      "UEFA Champions League",
      "UEFA Europa League",
      "UEFA Conference League",
      "J1 League",
      "K League 1",
      "A-League",
  ]

  for ev in events:
    if ev.get("status", {}).get("code") == 100:
      ev_id = ev["id"]
      league_name = ev.get("tournament", {}).get("name", "")

      if TARGET_LEAGUES and not any(t in league_name for t in TARGET_LEAGUES):
        continue

      if ev_id not in sent_ids:
        try:
          incidents, stats = get_match_details(ev_id)
          message = parse_and_format(ev, incidents, stats)
          send_telegram(message)
          sent_ids.append(ev_id)
          new_sent = True
          print(f"已發送賽事: {ev_id}")
        except Exception as e:
          print(f"處理賽事 {ev_id} 失敗:", e)

  if new_sent:
    save_sent_matches(sent_ids)


if __name__ == "__main__":
  main()
