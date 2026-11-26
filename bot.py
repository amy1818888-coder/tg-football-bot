from datetime import datetime, timezone
import json
import os
from urllib.parse import urlunparse
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HISTORY_FILE = "sent_matches.json"

ESPN_NETLOC = ".".join(["site", "api", "espn", "com"])
TG_NETLOC = ".".join(["api", "telegram", "org"])
PATH_PREFIX = "/".join(["", "apis", "site", "v2", "sports", "soccer"])

LEAGUES = {
    "eng.1": "英格蘭超級聯賽 (Premier League)",
    "eng.2": "英格蘭冠軍聯賽 (Championship)",
    "eng.fa": "英格蘭足總盃 (FA Cup)",
    "eng.league_cup": "英格蘭聯賽盃 (EFL Cup)",
    "esp.1": "西班牙甲組聯賽 (LaLiga)",
    "esp.copa_del_rey": "西班牙國王盃 (Copa del Rey)",
    "ita.1": "意大利甲組聯賽 (Serie A)",
    "ita.coppa_italia": "意大利盃 (Coppa Italia)",
    "ger.1": "德國甲組聯賽 (Bundesliga)",
    "ger.dfb_pokal": "德國盃 (DFB Pokal)",
    "fra.1": "法國甲組聯賽 (Ligue 1)",
    "uefa.champions": "歐洲聯賽冠軍盃 (UEFA Champions League)",
    "uefa.europa": "歐霸盃 (UEFA Europa League)",
    "uefa.europa.conf": "歐洲協會聯賽 (UEFA Conference League)",
    "ned.1": "荷蘭甲組聯賽 (Eredivisie)",
    "por.1": "葡萄牙超級聯賽 (Liga Portugal)",
    "sco.1": "蘇格蘭超級聯賽 (Scottish Premiership)",
    "jpn.1": "日本職業聯賽 (J1 League)",
    "kor.1": "南韓職業聯賽 (K League 1)",
    "aus.1": "澳洲職業聯賽 (A-League)",
    "usa.1": "美國職業聯賽 (MLS)",
    "fifa.worldq.uefa": "世界盃歐洲區外圍賽",
    "fifa.worldq.conmebol": "世界盃南美區外圍賽",
    "fifa.worldq.afc": "世界盃亞洲區外圍賽",
    "uefa.nations": "歐洲國家聯賽 (UEFA Nations League)",
}


def load_sent_matches():
  if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
      return json.load(f)
  return []


def save_sent_matches(match_ids):
  with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(match_ids[-500:], f)


def get_match_summary(league_code, event_id):
  url = urlunparse((
      "https",
      ESPN_NETLOC,
      f"{PATH_PREFIX}/{league_code}/summary",
      "",
      f"event={event_id}",
      "",
  ))
  res = requests.get(url, timeout=15)
  if res.status_code == 200:
    return res.json()
  return {}


def parse_and_format(league_name, event, summary):
  comps = event.get("competitions", [])
  comp = comps if comps else {}
  competitors = comp.get("competitors", [])

  home_team_obj = next(
      (c for c in competitors if c.get("homeAway") == "home"),
      competitors if competitors else {},
  )
  away_team_obj = next(
      (c for c in competitors if c.get("homeAway") == "away"),
      competitors if len(competitors) > 1 else {},
  )

  home_team = home_team_obj.get("team", {}).get("displayName", "主隊")
  away_team = away_team_obj.get("team", {}).get("displayName", "客隊")
  home_id = home_team_obj.get("team", {}).get("id")
  away_id = away_team_obj.get("team", {}).get("id")

  home_score = home_team_obj.get("score", "0")
  away_score = away_team_obj.get("score", "0")

  ht_home, ht_away = "0", "0"
  if home_team_obj.get("linescores"):
    ht_home = str(int(home_team_obj["linescores"].get("value", 0)))
  if away_team_obj.get("linescores"):
    ht_away = str(int(away_team_obj["linescores"].get("value", 0)))

  ft_corners_h, ft_corners_a = "0", "0"
  home_yellow, away_yellow = "0", "0"
  home_red, away_red = "0", "0"

  for team_stat in summary.get("boxscore", {}).get("teams", []):
    t_id = team_stat.get("team", {}).get("id")
    stats_dict = {
        s.get("name"): s.get("displayValue", "0")
        for s in team_stat.get("statistics", [])
    }
    if t_id == home_id:
      ft_corners_h = stats_dict.get("wonCorners", "0")
      home_yellow = stats_dict.get("yellowCards", "0")
      home_red = stats_dict.get("redCards", "0")
    elif t_id == away_id:
      ft_corners_a = stats_dict.get("wonCorners", "0")
      away_yellow = stats_dict.get("yellowCards", "0")
      away_red = stats_dict.get("redCards", "0")

  home_goals, away_goals = [], []
  for detail in comp.get("details", []):
    if detail.get("scoringPlay"):
      clock = detail.get("clock", {}).get("displayValue", "")
      athletes = detail.get("athletesInvolved", [])
      scorer = (
          athletes.get("displayName", "未知球員") if athletes else "入球"
      )
      note = ""
      if detail.get("penaltyKick"):
        note = " (十二碼)"
      elif detail.get("ownGoal"):
        note = " (烏龍球)"

      goal_line = f"{scorer} {clock}{note}"
      team_id = detail.get("team", {}).get("id")
      if team_id == home_id:
        home_goals.append(goal_line)
      else:
        away_goals.append(goal_line)

  home_goals_text = "\n".join(home_goals) if home_goals else "無入球"
  away_goals_text = "\n".join(away_goals) if away_goals else "無入球"

  msg = f"""🏁 <b>完場</b>
🟢 {league_name}
{home_team} <b>{home_score} : {away_score}</b> {away_team}

⚽ {home_team}
{home_goals_text}

⚽ {away_team}
{away_goals_text}

🚩 角球 {ft_corners_h} : {ft_corners_a}
🟨 黃牌 {home_yellow}:{away_yellow}   🟥 紅牌 {home_red}:{away_red}
半場：{ht_home}:{ht_away}"""
  return msg


def send_telegram(text):
  tg_url = urlunparse(
      ("https", TG_NETLOC, f"/bot{BOT_TOKEN}/sendMessage", "", "", "")
  )
  payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
  r = requests.post(tg_url, json=payload, timeout=10)
  print("Telegram 推播狀態:", r.status_code)


def is_recently_finished(event_date_str):
  """只允許開賽時間在過去 3.5 小時內的比賽（即剛剛踢完 90 分鐘的即時完場賽事），過濾掉隔夜舊賽果"""
  try:
    start_dt = datetime.strptime(event_date_str, "%Y-%m-%dT%H:%MZ").replace(
        tzinfo=timezone.utc
    )
    now_dt = datetime.now(timezone.utc)
    hours_passed = (now_dt - start_dt).total_seconds() / 3600.0
    return 1.5 <= hours_passed <= 3.5
  except Exception:
    return True


def main():
  sent_ids = load_sent_matches()
  new_sent = False

  for league_code, league_name in LEAGUES.items():
    # 不帶任何日期參數，直接抓取 ESPN 當下最新即時計分板
    url = urlunparse(
        ("https", ESPN_NETLOC, f"{PATH_PREFIX}/{league_code}/scoreboard", "", "", "")
    )
    try:
      res = requests.get(url, timeout=15)
      if res.status_code != 200:
        continue

      events = res.json().get("events", [])
      for ev in events:
        status_state = ev.get("status", {}).get("type", {}).get("state")
        if status_state == "post":
          ev_id = str(ev["id"])
          ev_date = ev.get("date", "")

          # 過濾掉超過 3.5 小時前的舊賽事，確保只推送剛剛即時完場的比賽
          if not is_recently_finished(ev_date):
            continue

          if ev_id not in sent_ids:
            summary = get_match_summary(league_code, ev_id)
            message = parse_and_format(league_name, ev, summary)
            send_telegram(message)
            sent_ids.append(ev_id)
            new_sent = True
            print(f"已即時發送完場賽事: {ev_id} ({league_name})")
    except Exception as e:
      print(f"讀取聯賽 {league_code} 錯誤:", e)

  if not new_sent:
    print("目前時段暫無剛剛完場的新賽事（每 5 分鐘會自動持續監測）。")
  else:
    save_sent_matches(sent_ids)


if __name__ == "__main__":
  main()
