from datetime import datetime, timezone
import json
import os
import time
from urllib.parse import urlunparse
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HISTORY_FILE = "sent_events.json"

ESPN_NETLOC = ".".join(["site", "api", "espn", "com"])
TG_NETLOC = ".".join(["api", "telegram", "org"])
PATH_PREFIX = "/".join(["", "apis", "site", "v2", "sports", "soccer"])

# 聯賽設定：(香港慣用簡稱, 專屬圓點Emoji)
LEAGUES = {
    "eng.1": ("英超", "🟣"),
    "eng.2": ("英冠", "🔵"),
    "eng.fa": ("英足盃", "🔴"),
    "eng.league_cup": ("英聯盃", "🟢"),
    "esp.1": ("西甲", "🟡"),
    "ita.1": ("意甲", "🔵"),
    "ger.1": ("德甲", "🔴"),
    "fra.1": ("法甲", "🔵"),
    "uefa.champions": ("歐聯", "🔵"),
    "uefa.europa": ("歐霸", "🟠"),
    "uefa.europa.conf": ("歐協聯", "🟢"),
    "ned.1": ("荷甲", "🟠"),
    "por.1": ("葡超", "🟢"),
    "jpn.1": ("日職", "🔴"),
    "kor.1": ("韓職", "🔵"),
    "aus.1": ("澳職", "🟡"),
    "usa.1": ("美職", "🔵"),
}


def load_history():
  if os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
      return json.load(f)
  return []


def save_history(event_ids):
  with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump(event_ids[-1000:], f)


def send_telegram(text):
  tg_url = urlunparse(
      ("https", TG_NETLOC, f"/bot{BOT_TOKEN}/sendMessage", "", "", "")
  )
  payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
  try:
    r = requests.post(tg_url, json=payload, timeout=10)
    print("Telegram 推播狀態:", r.status_code)
  except Exception as e:
    print("發送失敗:", e)


def get_match_summary(league_code, event_id):
  url = urlunparse((
      "https",
      ESPN_NETLOC,
      f"{PATH_PREFIX}/{league_code}/summary",
      "",
      f"event={event_id}",
      "",
  ))
  res = requests.get(url, timeout=10)
  return res.json() if res.status_code == 200 else {}


def scan_live_and_finished():
  sent_ids = load_history()
  updated = False

  goal_alerts = []
  card_alerts = []

  for league_code, (league_zh, dot_emoji) in LEAGUES.items():
    url = urlunparse(
        ("https", ESPN_NETLOC, f"{PATH_PREFIX}/{league_code}/scoreboard", "", "", "")
    )
    try:
      res = requests.get(url, timeout=10)
      if res.status_code != 200:
        continue

      events = res.json().get("events", [])
      for ev in events:
        ev_id = str(ev["id"])
        status_state = ev.get("status", {}).get("type", {}).get("state")

        if status_state not in ["in", "post"]:
          continue

        comps = ev.get("competitions", [])
        comp = comps[0] if comps else {}
        competitors = comp.get("competitors", [])

        home_obj = next(
            (c for c in competitors if c.get("homeAway") == "home"),
            competitors[0] if competitors else {},
        )
        away_obj = next(
            (c for c in competitors if c.get("homeAway") == "away"),
            competitors[1] if len(competitors) > 1 else {},
        )

        home_name = home_obj.get("team", {}).get("displayName", "主隊")
        away_name = away_obj.get("team", {}).get("displayName", "客隊")
        home_id = home_obj.get("team", {}).get("id")
        home_score = home_obj.get("score", "0")
        away_score = away_obj.get("score", "0")

        # 1. 掃描即時入球與紅牌
        for idx, detail in enumerate(comp.get("details", [])):
          is_goal = detail.get("scoringPlay", False)
          is_red = detail.get("redCard", False)

          if not (is_goal or is_red):
            continue

          clock = detail.get("clock", {}).get("displayValue", "")
          unique_key = f"{ev_id}_{'G' if is_goal else 'R'}_{clock}_{idx}"

          if unique_key not in sent_ids:
            team_id = detail.get("team", {}).get("id")
            scoring_team = home_name if team_id == home_id else away_name

            athletes = detail.get("athletesInvolved", [])
            player_name = (
                athletes[0].get("displayName", "") if athletes else ""
            )

            if is_goal:
              note = ""
              if detail.get("penaltyKick"):
                note = " (十二碼)"
              elif detail.get("ownGoal"):
                note = " (烏龍球)"
              elif len(athletes) > 1:
                assist = athletes[1].get("displayName", "")
                if assist:
                  note = f" (助攻：{assist})"

              player_line = f"   👟 {player_name}{note}" if player_name else ""
              block = (
                  f"⚽ <b>入波！{scoring_team}</b>\n"
                  f"{dot_emoji} {league_zh}\n"
                  f"{home_name} <b>{home_score} : {away_score}</b> {away_name}\n"
                  f"⏱ {clock}{player_line}"
              )
              goal_alerts.append(block)

            elif is_red:
              player_line = f"   👤 {player_name}" if player_name else ""
              block = (
                  f"🟥 <b>紅牌！{scoring_team}</b>\n"
                  f"{dot_emoji} {league_zh}\n"
                  f"{home_name} <b>{home_score} : {away_score}</b> {away_name}\n"
                  f"⏱ {clock}{player_line}"
              )
              card_alerts.append(block)

            sent_ids.append(unique_key)
            updated = True

        # 2. 掃描完場戰報（含角球統計）
        ft_key = f"{ev_id}_FT"
        if status_state == "post" and ft_key not in sent_ids:
          ev_date = ev.get("date", "")
          try:
            start_dt = datetime.strptime(ev_date, "%Y-%m-%dT%H:%MZ").replace(
                tzinfo=timezone.utc
            )
            hours_passed = (
                datetime.now(timezone.utc) - start_dt
            ).total_seconds() / 3600.0
            if not (1.5 <= hours_passed <= 3.5):
              continue
          except Exception:
            pass

          summary = get_match_summary(league_code, ev_id)
          ft_corners_h, ft_corners_a = "0", "0"
          for t_stat in summary.get("boxscore", {}).get("teams", []):
            t_id = t_stat.get("team", {}).get("id")
            s_dict = {
                s.get("name"): s.get("displayValue", "0")
                for s in t_stat.get("statistics", [])
            }
            if t_id == home_id:
              ft_corners_h = s_dict.get("wonCorners", "0")
            else:
              ft_corners_a = s_dict.get("wonCorners", "0")

          ft_msg = (
              f"🏁 <b>完場</b>\n"
              f"{dot_emoji} {league_zh}\n"
              f"{home_name} <b>{home_score} : {away_score}</b> {away_name}\n"
              f"🚩 角球 {ft_corners_h} : {ft_corners_a}"
          )
          send_telegram(ft_msg)
          sent_ids.append(ft_key)
          updated = True

    except Exception as e:
      print(f"掃描 {league_code} 錯誤:", e)

  if len(goal_alerts) == 1:
    send_telegram(goal_alerts[0])
  elif len(goal_alerts) > 1:
    header = f"📣 <b>入波快訊（{len(goal_alerts)}則）</b>\n\n"
    send_telegram(header + "\n\n".join(goal_alerts))

  for c_msg in card_alerts:
    send_telegram(c_msg)

  if updated:
    save_history(sent_ids)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 已推送最新賽況！")
  else:
    print("目前暫無新入波、紅牌或剛完場賽事。")


if __name__ == "__main__":
  if os.environ.get("GITHUB_ACTIONS") == "true":
    scan_live_and_finished()
  else:
    print("🚀 秒級即時播報機械人已啟動（每 25 秒掃描一次）...")
    while True:
      scan_live_and_finished()
      time.sleep(25)
