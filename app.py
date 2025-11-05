from flask import Flask, render_template, request
import requests

app = Flask(__name__)

# === 模擬選項列表 ===
GENRES = ["RPG", "FPS", "MOBA", "Open-World", "Stealth", "Souls-like"]
COMPANIES = [
    "Rockstar", "Ubisoft", "Fromsoft", "Activision", "Bethesda",
    "Capcom", "Electronic Arts", "CD Projekt", "Sony Interactive Entertainment",
    "Xbox Game Studio", "Valve", "Konami", "Square Enix", "SEGA", "2K Games"
]
RELEASES = ["2025 秋季", "2025 夏季", "2024 冬季", "2024 春季", "2023 全年", "更早"]
RATINGS = ["普遍級", "輔12", "輔15", "18+"]


@app.route("/")
def index():
    return render_template(
        "index.html",
        genres=GENRES,
        companies=COMPANIES,
        releases=RELEASES,
        ratings=RATINGS,
    )


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    company = request.args.get("company", "").strip()
    release = request.args.get("release", "").strip()
    rating = request.args.get("rating", "").strip()

    # 🔸 常見遊戲公司映射表（可再擴充）
    COMPANY_GAMES = {
        "Fromsoft": ["Elden Ring", "Dark Souls III", "Sekiro", "Armored Core VI"],
        "Ubisoft": ["Assassin's Creed Valhalla", "Far Cry 6", "Watch Dogs Legion", "The Crew Motorfest"],
        "Rockstar": ["Grand Theft Auto V", "Red Dead Redemption 2", "L.A. Noire"],
        "Bethesda": ["Starfield", "Skyrim", "Fallout 4", "DOOM Eternal"],
        "Capcom": ["Resident Evil 4", "Monster Hunter World", "Street Fighter 6"],
        "CD Projekt": ["Cyberpunk 2077", "The Witcher 3"],
        "Activision": ["Call of Duty: Modern Warfare III", "Crash Bandicoot N. Sane Trilogy"],
        "2K Games": ["BioShock Infinite", "NBA 2K25", "Borderlands 3"],
        "Square Enix": ["Final Fantasy VII Remake", "NieR:Automata", "Kingdom Hearts III"],
        "SEGA": ["Yakuza: Like a Dragon", "Persona 5 Royal", "Sonic Frontiers"],
        "Konami": ["Metal Gear Solid V", "Silent Hill 2", "Castlevania: Lords of Shadow"],
        "Electronic Arts": ["Battlefield 2042", "Apex Legends", "The Sims 4", "FIFA 23"],
        "Sony Interactive Entertainment": ["God of War", "Horizon Zero Dawn", "Days Gone", "Ghost of Tsushima"],
        "Xbox Game Studio": ["Forza Horizon 5", "Halo Infinite", "Starfield"],
        "Valve": ["Half-Life: Alyx", "Portal 2", "Dota 2", "Counter-Strike 2"],
    }

    results = []

    # 🎯 若沒輸入關鍵字，但選了公司 → 查該公司預設遊戲列表
    if not query and company:
        search_list = COMPANY_GAMES.get(company, [])
    else:
        search_list = [query] if query else []

    # 若沒輸入關鍵字也沒選公司但選了類型，用類型當搜尋關鍵字
    if not search_list and genre:
        search_list = [genre]

    if not search_list:
        return render_template("results.html", results=[], count=0)

    for term in search_list:
        search_url = f"https://store.steampowered.com/api/storesearch/?term={term}&cc=us&l=en"
        try:
            search_res = requests.get(search_url, timeout=8).json()
        except Exception:
            continue

        if not search_res or "items" not in search_res:
            continue

        for item in search_res["items"][:3]:  # 每個搜尋詞最多取3筆，避免爆量
            appid = item["id"]
            name = item["name"]

            # 取得詳細資訊
            details_url = f"https://store.steampowered.com/api/appdetails?appids={appid}&cc=us&l=en"
            try:
                detail_res = requests.get(details_url, timeout=8).json()
                data = detail_res.get(str(appid), {}).get("data")
            except Exception:
                continue

            if not data:
                continue

            price = "Free" if not data.get(
                "price_overview") else f"${data['price_overview']['final'] / 100:.2f}"
            company_data = ", ".join(data.get("publishers", [])) or "未知"
            genre_data = ", ".join([g["description"] for g in data.get(
                "genres", [])]) if data.get("genres") else "N/A"
            release_date = data.get("release_date", {}).get("date", "未知")
            header_image = data.get("header_image")
            review_summary = data.get("metacritic", {}).get("score", "N/A")

            # 篩選條件比對
            if company and company.lower() not in company_data.lower():
                continue
            if genre and genre.lower() not in genre_data.lower():
                continue

            results.append({
                "appid": appid,
                "name": name,
                "price": price,
                "company": company_data,
                "genre": genre_data,
                "release": release_date,
                "rating": "N/A",
                "review_summary": review_summary,
                "header_image": header_image
            })

    return render_template("results.html", results=results, count=len(results))

    # 呼叫 Steam 搜尋 API 找 appid
    search_url = f"https://store.steampowered.com/api/storesearch/?term={query}&cc=us&l=en"
    search_res = requests.get(search_url).json()

    if not search_res or "items" not in search_res or len(search_res["items"]) == 0:
        return render_template("results.html", results=[], count=0)

    results = []
    for item in search_res["items"][:9]:  # 取前9個結果
        appid = item["id"]
        name = item["name"]

        # 再查詳細資料
        details_url = f"https://store.steampowered.com/api/appdetails?appids={appid}&cc=us&l=en"
        detail_res = requests.get(details_url).json()
        data = detail_res.get(str(appid), {}).get("data")

        if not data:
            continue

        price = "Free" if not data.get(
            "price_overview") else f"${data['price_overview']['final'] / 100:.2f}"
        company = ", ".join(data.get("publishers", [])) or "未知"
        genre = ", ".join([g["description"] for g in data.get(
            "genres", [])]) if data.get("genres") else "N/A"
        release_date = data.get("release_date", {}).get("date", "未知")
        header_image = data.get("header_image")
        review_summary = data.get("metacritic", {}).get("score", "N/A")

        results.append({
            "appid": appid,
            "name": name,
            "price": price,
            "company": company,
            "genre": genre,
            "release": release_date,
            "rating": "N/A",
            "review_summary": review_summary,
            "header_image": header_image
        })

    return render_template("results.html", results=results, count=len(results))


if __name__ == "__main__":
    app.run(debug=True)
