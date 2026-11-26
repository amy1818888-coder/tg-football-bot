from datetime import datetime, timezone
import json, os, time
from urllib.parse import urlunparse
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HISTORY_FILE = "sent_matches.json"
ESPN = ".".join(["site", "api", "espn", "com"])
TG = ".".join(["api", "telegram", "org"])
PATH = "/".join(["", "apis", "site", "v2", "sports", "soccer"])

LEAGUES = {
    "eng.1": ("英超", "🟣"), "eng.2": ("英冠", "🔵"), "eng.fa": ("英足盃", "🔴"),
    "esp.1": ("西甲", "🟡"), "ita.1": ("意甲", "🔵"), "ger.1": ("德甲", "🔴"),
    "fra.1": ("法甲", "🔵"), "uefa.champions": ("歐聯", "🔵"), "uefa.europa": ("歐霸", "🟠"),
    "uefa.europa.conf": ("歐協聯", "🟢"), "ned.1": ("荷甲", "🟠"), "por.1": ("葡超", "🟢"),
    "jpn.1": ("日職", "🔴"), "kor.1": ("韓職", "🔵"), "aus.1": ("澳職", "🟡"),
}

TEAMS = {
    "Arsenal": "阿仙奴", "Aston Villa": "阿士東維拉", "AFC Bournemouth": "般尼茅夫", "Brentford": "賓福特",
    "Brighton & Hove Albion": "白禮頓", "Chelsea": "車路士", "Crystal Palace": "水晶宮", "Everton": "愛華頓",
    "Fulham": "富咸", "Ipswich Town": "葉士域治", "Leicester City": "李斯特城", "Liverpool": "利物浦",
    "Manchester City": "曼城", "Manchester United": "曼聯", "Newcastle United": "紐卡素",
    "Nottingham Forest": "諾定咸森林", "Southampton": "修咸頓", "Tottenham Hotspur": "熱刺",
    "West Ham United": "韋斯咸", "Wolverhampton Wanderers": "狼隊", "Leeds United": "列斯聯",
    "Burnley": "般尼", "Sheffield United": "錫菲聯", "Sunderland": "新特蘭", "Middlesbrough": "米杜士堡",
    "Real Madrid": "皇家馬德里", "Barcelona": "巴塞隆拿", "Atletico Madrid": "馬德里體育會",
    "Atlético Madrid": "馬德里體育會", "Athletic Bilbao": "畢爾包", "Real Sociedad": "皇家蘇斯達",
    "Real Betis": "貝迪斯", "Villarreal": "維拉利爾", "Valencia": "華倫西亞", "Sevilla": "西維爾",
    "Girona": "基羅納", "Celta Vigo": "切爾達", "Osasuna": "奧沙辛拿", "Getafe": "基達菲",
    "Rayo Vallecano": "華歷簡奴", "Mallorca": "馬略卡", "Inter Milan": "國際米蘭", "AC Milan": "AC米蘭",
    "Juventus": "祖雲達斯", "Napoli": "拿玻里", "AS Roma": "羅馬", "Lazio": "拉素", "Atalanta": "阿特蘭大",
    "Fiorentina": "費倫天拿", "Bologna": "博洛尼亞", "Torino": "拖連奴", "Udinese": "烏甸尼斯",
    "Bayern Munich": "拜仁慕尼黑", "Borussia Dortmund": "多蒙特", "RB Leipzig": "RB萊比錫",
    "Bayer Leverkusen": "利華古遜", "Eintracht Frankfurt": "法蘭克福", "VfB Stuttgart": "史特加",
    "SC Freiburg": "弗賴堡", "VfL Wolfsburg": "禾夫斯堡", "Paris Saint-Germain": "巴黎聖日耳門",
    "AS Monaco": "摩納哥", "Marseille": "馬賽", "Lille": "里爾", "Lyon": "里昂", "Nice": "尼斯",
    "Ajax": "阿積士", "PSV Eindhoven": "燕豪芬", "Feyenoord": "飛燕諾", "AZ Alkmaar": "阿爾克馬爾",
    "FC Twente": "川迪", "Benfica": "賓菲加", "FC Porto": "波圖", "Sporting CP": "士砵亭", "Braga": "布拉加",
    "Celtic": "些路迪", "Rangers": "格拉斯哥流浪", "Galatasaray": "加拉塔沙雷", "Fenerbahce": "費倫巴治",
    "Club Brugge": "布魯日", "Anderlecht": "安德列治", "KAA Gent": "真特", "Sint-Truidense": "聖圖爾登",
    "Hajduk Split": "夏德", "Dinamo Zagreb": "薩格勒布戴拿模", "Red Star Belgrade": "貝爾格萊德紅星",
    "F.C. København": "哥本哈根", "FC Copenhagen": "哥本哈根", "Viking FK": "維京",
    "Bodo/Glimt": "波杜基林特", "Bodø/Glimt": "波杜基林特", "FC Midtjylland": "米迪蘭特",
    "Olympiacos": "奧林比亞高斯", "PAOK": "PAOK沙朗歷基", "Panathinaikos": "彭拿典奈高斯",
    "Slavia Prague": "布拉格斯拉維亞", "Sparta Prague": "布拉格斯巴達", "Young Boys": "年青人",
    "Vissel Kobe": "神戶勝利船", "Yokohama F. Marinos": "橫濱水手", "Kawasaki Frontale": "川崎前鋒",
    "Urawa Red Diamonds": "浦和紅鑽", "Kashima Antlers": "鹿島鹿角", "Sanfrecce Hiroshima": "廣島三箭",
    "Ulsan HD": "蔚山HD", "Pohang Steelers": "浦項制鐵", "FC Seoul": "FC首爾",
    "Melbourne City": "墨爾本城", "Melbourne Victory": "墨爾本勝利", "Sydney FC": "FC悉尼",
    "Western Sydney Wanderers": "西悉尼流浪者", "Central Coast Mariners": "中岸水手",
    "Adelaide United": "阿德萊德聯", "Brisbane Roar": "布里斯班獅吼", "Perth Glory": "珀斯光輝",
    "Wellington Phoenix": "威靈頓鳳凰", "Macarthur FC": "麥克阿瑟FC", "Auckland FC": "奧克蘭FC",
}

def zh(name):
    return TEAMS.get(name, name)

def hours_since_start(ev_date):
    try:
        dt = datetime.strptime(ev_date[:16] + "Z", "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
    except Exception:
        return 999.0

def send_tg(text):
    u = urlunparse(("https", TG, f"/bot{BOT_TOKEN}/sendMessage", "", "", ""))
    requests.post(u, json={"chat_id": CHAT_ID, "text": text}, timeout=10)

def run():
    sent = json.load(open(HISTORY_FILE)) if os.path.exists(HISTORY_FILE) else []
    updated, goals, cards = False, [], []
    for code, (lg, dot) in LEAGUES.items():
        u = urlunparse(("https", ESPN, f"{PATH}/{code}/scoreboard", "", "", ""))
        r = requests.get(u, timeout=10)
        if r.status_code != 200: continue
        for ev in r.json().get("events", []):
            eid, st = str(ev["id"]), ev.get("status", {}).get("type", {}).get("state")
            if st not in ["in", "post"]: continue
            hrs = hours_since_start(ev.get("date", ""))
            comp = next(iter(ev.get("competitions", [])), {})
            comps_list = comp.get("competitors", [])
            h = next((c for c in comps_list if c.get("homeAway") == "home"), next(iter(comps_list), {}))
            a = next((c for c in comps_list if c.get("homeAway") == "away"), {})
            hn, an, hid = zh(h.get("team", {}).get("displayName", "主隊")), zh(a.get("team", {}).get("displayName", "客隊")), h.get("team", {}).get("id")
            hs, as_ = h.get("score", "0"), a.get("score", "0")

            # 1. 嚴格限定：只有「正在進行中 (in)」才發即時入波與紅牌
            if st == "in":
                for i, d in enumerate(comp.get("details", [])):
                    ig, ir = d.get("scoringPlay", False), d.get("redCard", False)
                    if not (ig or ir): continue
                    ck = d.get("clock", {}).get("displayValue", "")
                    key = f"{eid}_{'G' if ig else 'R'}_{ck}_{i}"
                    if key not in sent:
                        steam = hn if d.get("team", {}).get("id") == hid else an
                        p = next(iter(d.get("athletesInvolved", [])), {}).get("displayName", "")
                        if ig:
                            note = " (十二碼)" if d.get("penaltyKick") else (" (烏龍球)" if d.get("ownGoal") else "")
                            goals.append(f"⚽ 入波！{steam}\n{dot} {lg}\n{hn} {hs} : {as_} {an}\n⏱ {ck}   👟 {p}{note}")
                        else:
                            cards.append(f"🟥 紅牌！{steam}\n{dot} {lg}\n{hn} {hs} : {as_} {an}\n⏱ {ck}   👤 {p}")
                        sent.append(key); updated = True

            # 2. 只有「剛剛完場 (post 且開賽在 1.5~2.5 小時內)」才發完場角球戰報
            ft_key = f"{eid}_FT"
            if st == "post" and (1.5 <= hrs <= 2.5) and ft_key not in sent:
                su = urlunparse(("https", ESPN, f"{PATH}/{code}/summary", "", f"event={eid}", ""))
                s_res = requests.get(su, timeout=10)
                sr = s_res.json() if s_res.status_code == 200 else {}
                ch, ca = "0", "0"
                for ts in sr.get("boxscore", {}).get("teams", []):
                    sd = {s["name"]: s.get("displayValue", "0") for s in ts.get("statistics", [])}
                    if ts["team"]["id"] == hid: ch = sd.get("wonCorners", "0")
                    else: ca = sd.get("wonCorners", "0")
                send_tg(f"🏁 完場\n{dot} {lg}\n{hn} {hs} : {as_} {an}\n🚩 角球 {ch} : {ca}")
                sent.append(ft_key); updated = True

    if len(goals) == 1: send_tg(next(iter(goals)))
    elif len(goals) > 1: send_tg(f"📣 入波快訊（{len(goals)}則）\n\n" + "\n\n".join(goals))
    for c in cards: send_tg(c)
    if updated:
        json.dump(sent[-1000:], open(HISTORY_FILE, "w"))
        print("已推送最新即時賽況！")
    else:
        print("目前暫無進行中入波或剛剛完場賽事。")

if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") == "true": run()
    else:
        while True: run(); time.sleep(25)
