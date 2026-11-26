from datetime import datetime, timezone
import json
import os
import time
from urllib.parse import urlunparse
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HISTORY_FILE = "sent_matches.json"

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

# 香港馬會（HKJC）道地繁體中文球隊譯名對照表
HKJC_TEAMS = {
    # 英超 & 英冠
    "Arsenal": "阿仙奴",
    "Aston Villa": "阿士東維拉",
    "AFC Bournemouth": "般尼茅夫",
    "Bournemouth": "般尼茅夫",
    "Brentford": "賓福特",
    "Brighton & Hove Albion": "白禮頓",
    "Brighton": "白禮頓",
    "Burnley": "般尼",
    "Chelsea": "車路士",
    "Crystal Palace": "水晶宮",
    "Everton": "愛華頓",
    "Fulham": "富咸",
    "Ipswich Town": "葉士域治",
    "Leeds United": "列斯聯",
    "Leicester City": "李斯特城",
    "Liverpool": "利物浦",
    "Manchester City": "曼城",
    "Manchester United": "曼聯",
    "Newcastle United": "紐卡素",
    "Nottingham Forest": "諾定咸森林",
    "Sheffield United": "錫菲聯",
    "Southampton": "修咸頓",
    "Sunderland": "新特蘭",
    "Tottenham Hotspur": "熱刺",
    "West Ham United": "韋斯咸",
    "Wolverhampton Wanderers": "狼隊",
    "Wolves": "狼隊",
    "Luton Town": "盧頓",
    "Middlesbrough": "米杜士堡",
    "Norwich City": "諾域治",
    "Coventry City": "高雲地利",
    "West Bromwich Albion": "西布朗",
    "Watford": "屈福特",
    "Blackburn Rovers": "布力般流浪",
    "Stoke City": "史篤城",
    "Millwall": "米禾爾",
    "Queens Park Rangers": "昆士柏流浪",
    "Bristol City": "布里斯托城",
    "Hull City": "侯城",
    "Preston North End": "普雷斯頓",
    "Cardiff City": "卡迪夫城",
    "Swansea City": "史雲斯",
    "Plymouth Argyle": "普利茅夫",
    "Sheffield Wednesday": "錫周三",
    # 西甲
    "Real Madrid": "皇家馬德里",
    "Barcelona": "巴塞隆拿",
    "Atletico Madrid": "馬德里體育會",
    "Atlético Madrid": "馬德里體育會",
    "Athletic Bilbao": "畢爾包",
    "Athletic Club": "畢爾包",
    "Real Sociedad": "皇家蘇斯達",
    "Real Betis": "貝迪斯",
    "Villarreal": "維拉利爾",
    "Valencia": "華倫西亞",
    "Sevilla": "西維爾",
    "Girona": "基羅納",
    "Celta Vigo": "切爾達",
    "Osasuna": "奧沙辛拿",
    "Getafe": "基達菲",
    "Rayo Vallecano": "華歷簡奴",
    "Mallorca": "馬略卡",
    "Las Palmas": "拉斯彭馬斯",
    "Alaves": "艾拉維斯",
    "Deportivo Alavés": "艾拉維斯",
    "Espanyol": "愛斯賓奴",
    "Leganes": "雷加利斯",
    "Real Valladolid": "華拉度列",
    # 意甲
    "Inter Milan": "國際米蘭",
    "Internazionale": "國際米蘭",
    "AC Milan": "AC米蘭",
    "Juventus": "祖雲達斯",
    "Napoli": "拿玻里",
    "AS Roma": "羅馬",
    "Roma": "羅馬",
    "Lazio": "拉素",
    "Atalanta": "阿特蘭大",
    "Fiorentina": "費倫天拿",
    "Bologna": "博洛尼亞",
    "Torino": "拖連奴",
    "Udinese": "烏甸尼斯",
    "Genoa": "熱拿亞",
    "Monza": "蒙沙",
    "Lecce": "萊切",
    "Cagliari": "卡利亞里",
    "Hellas Verona": "維羅納",
    "Empoli": "安玻里",
    "Parma": "帕爾馬",
    "Como": "科木",
    "Venezia": "威尼斯",
    # 德甲
    "Bayern Munich": "拜仁慕尼黑",
    "Borussia Dortmund": "多蒙特",
    "RB Leipzig": "RB萊比錫",
    "Bayer Leverkusen": "利華古遜",
    "Eintracht Frankfurt": "法蘭克福",
    "VfB Stuttgart": "史特加",
    "SC Freiburg": "弗賴堡",
    "VfL Wolfsburg": "禾夫斯堡",
    "Borussia Monchengladbach": "慕遜加柏",
    "Borussia Mönchengladbach": "慕遜加柏",
    "TSG Hoffenheim": "賀芬咸",
    "Werder Bremen": "雲達不萊梅",
    "Union Berlin": "柏林聯",
    "Mainz": "緬恩斯",
    "FSV Mainz 05": "緬恩斯",
    "FC Augsburg": "奧格斯堡",
    "VfL Bochum": "波琴",
    "FC Heidenheim": "海登咸",
    "FC St. Pauli": "聖保利",
    "Holstein Kiel": "基爾",
    # 法甲
    "Paris Saint-Germain": "巴黎聖日耳門",
    "AS Monaco": "摩納哥",
    "Monaco": "摩納哥",
    "Marseille": "馬賽",
    "Olympique Marseille": "馬賽",
    "Lille": "里爾",
    "Lyon": "里昂",
    "Olympique Lyonnais": "里昂",
    "Nice": "尼斯",
    "OGC Nice": "尼斯",
    "Lens": "朗斯",
    "RC Lens": "朗斯",
    "Rennes": "雷恩",
    "Stade Rennais": "雷恩",
    "Brest": "比斯特",
    "Stade Brestois": "比斯特",
    "Reims": "蘭斯",
    "Montpellier": "蒙彼利埃",
    "Strasbourg": "斯特拉斯堡",
    "Nantes": "南特",
    "Toulouse": "圖盧茲",
    "Le Havre": "勒哈弗爾",
    "Auxerre": "歐塞爾",
    "Angers": "昂熱",
    "Saint-Etienne": "聖伊天",
    # 歐戰 & 其他歐洲勁旅
    "Ajax": "阿積士",
    "PSV Eindhoven": "燕豪芬",
    "Feyenoord": "飛燕諾",
    "AZ Alkmaar": "阿爾克馬爾",
    "FC Twente": "川迪",
    "Benfica": "賓菲加",
    "FC Porto": "波圖",
    "Sporting CP": "士砵亭",
    "Sporting Lisbon": "士砵亭",
    "Braga": "布拉加",
    "Celtic": "些路迪",
    "Rangers": "格拉斯哥流浪",
    "Galatasaray": "加拉塔沙雷",
    "Fenerbahce": "費倫巴治",
    "Fenerbahçe": "費倫巴治",
    "Besiktas": "比錫達斯",
    "Club Brugge": "布魯日",
    "Anderlecht": "安德列治",
    "Red Bull Salzburg": "薩爾斯堡",
    "Sturm Graz": "格拉茨",
    "Shakhtar Donetsk": "薩克達",
    "Dynamo Kyiv": "基輔戴拿模",
    "Slavia Prague": "布拉格斯拉維亞",
    "Sparta Prague": "布拉格斯巴達",
    "Olympiacos": "奧林比亞高斯",
    "PAOK": "PAOK沙朗歷基",
    "Panathinaikos": "彭拿典奈高斯",
    "Bodo/Glimt": "波杜基林特",
    "Bodø/Glimt": "波杜基林特",
    "FC Midtjylland": "米迪蘭特",
    "FC Copenhagen": "哥本哈根",
    "Malmo FF": "馬模",
    "Young Boys": "年青人",
    "Dinamo Zagreb": "薩格勒布戴拿模",
    "Red Star Belgrade": "貝爾格萊德紅星",
    "Omonia Nicosia": "奧蒙尼亞",
    # 日職、韓職、澳職、美職
    "Vissel Kobe": "神戶勝利船",
    "Yokohama F. Marinos": "橫濱水手",
    "Kawasaki Frontale": "川崎前鋒",
    "Urawa Red Diamonds": "浦和紅鑽",
    "Kashima Antlers": "鹿島鹿角",
    "Sanfrecce Hiroshima": "廣島三箭",
    "Machida Zelvia": "町田澤維亞",
    "Gamba Osaka": "大阪飛腳",
    "Cerezo Osaka": "大阪櫻花",
    "FC Tokyo": "FC東京",
    "Nagoya Grampus": "名古屋鯨魚",
    "Ulsan HD": "蔚山HD",
    "Pohang Steelers": "浦項制鐵",
    "Jeonbuk Hyundai Motors": "全北汽車",
    "FC Seoul": "FC首爾",
    "Melbourne City": "墨爾本城",
    "Melbourne Victory": "墨爾本勝利",
    "Sydney FC": "FC悉尼",
    "Western Sydney Wanderers": "西悉尼流浪者",
    "Central Coast Mariners": "中岸水手",
    "Adelaide United": "阿德萊德聯",
    "Brisbane Roar": "布里斯班獅吼",
    "Perth Glory": "珀斯光輝",
    "Wellington Phoenix": "威靈頓鳳凰",
    "Macarthur FC": "麥克阿瑟FC",
    "Auckland FC": "奧克蘭FC",
    "Inter Miami CF": "國際邁阿密",
    "LA Galaxy": "洛杉磯銀河",
    "LAFC": "洛杉磯FC",
}


def to_hk_team(eng_name):
  """將英文隊名轉換為香港馬會繁體中文譯名，若無收錄則保留英文"""
  if eng_name in HKJC_TEAMS:
    return HKJC_TEAMS[eng_name]
  # 模糊比對（處理前後綴差異）
  for k, v in HKJC_TEAMS.items():
    if k.lower() == eng_name.lower():
      return v
  return eng_name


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

        # 轉換為香港馬會中文隊名
        home_name = to_hk_team(home_obj.get("team", {}).get("displayName", "主隊"))
        away_name = to_hk_team(away_obj.get("team", {}).get("displayName", "客隊"))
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

