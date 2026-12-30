"""OpenAlex API üzerinden günlük güncel akademik yayın tarayıcı.
Konu dışı sonuçları (biyoloji, edebiyat vb.) filtreler ve disiplin etiketlerini
yalnızca makale başlığına / özete göre doğru sınıflandırır.
"""
import datetime
import json
import pathlib
import urllib.parse
import urllib.request

DATA_FILE = pathlib.Path("literatur.json")

GEO_ANCHORS = (
    "geograph", "spatial", "place", "urban", "city", "landscape", "home",
    "housing", "domestic", "neighbourhood", "neighborhood", "region",
    "migration", "platform", "e-commerce", "workplace", "walking", "memory",
    "mapping", "psychogeograph", "phenomenolog", "topophil", "territory"
)

EXCLUDE_TERMS = (
    "hornet", "vespa", "hymenoptera", "shrimp", "hatchery", "aquaculture",
    "dante", "divine comedy", "greek tragedy", "zenodo", "call documentation",
    "fishery", "poultry", "enzyme", "peptide", "polymer", "solar cell"
)


def infer_discipline(title: str, custom_disciplines: list):
    t = title.lower()
    if any(b in t for b in EXCLUDE_TERMS):
        return None
    if not any(g in t for g in GEO_ANCHORS):
        return None

    for d in custom_disciplines or []:
        name = (d.get("name") or "").strip()
        query = (d.get("query") or "").lower()
        tokens = [tok for tok in query.replace(",", " ").split() if len(tok) >= 5]
        if name and tokens and any(tok in t for tok in tokens):
            return name

    if any(k in t for k in ("psychogeograph", "flaneur", "flâneur", "derive", "dérive", "melanchol", "emotional mapping", "carto-therapy", "urban walking")):
        return "Psikocoğrafya"
    if any(k in t for k in ("feminis", "gender", "social reproduction", "invisible labour", "invisible labor", "care platform", "women")):
        return "Feminist Coğrafya"
    if any(k in t for k in ("environmental psychology", "workplace attachment", "environmental comfort", "psychological need", "well-being", "stress")):
        return "Çevre Psikolojisi"
    if any(k in t for k in ("phenomenolog", "humanistic geography", "philosophy of geography", "epistemolog", "ontolog", "spatial theory")):
        return "Coğrafya Felsefesi"
    if any(k in t for k in ("sense of place", "place identity", "place attachment", "peri-urban", "therapeutic landscape", "belonging")):
        return "İnsan-Mekân Etkileşimi"
    if any(k in t for k in ("e-commerce", "home-based", "digital economy", "platform work", "taobao", "spatial inequality", "polarization")):
        return "Ekonomi Coğrafyası"
    return None


def fetch_openalex(query: str, per_page: int = 8):
    current_year = datetime.date.today().year
    params = urllib.parse.urlencode({
        "search": query,
        "filter": f"type:article,publication_year:2024-{current_year}",
        "sort": "publication_date:desc",
        "per-page": per_page,
    })
    url = f"https://api.openalex.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "AkademikArastirmaRadari/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8")).get("results", [])


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    papers = data.get("papers", [])
    custom_disciplines = data.get("disciplines", [])
    keywords = list(data.get("keywords", []))

    for d in custom_disciplines:
        q = (d.get("query") or "").strip()
        if q and q not in keywords:
            keywords.append(q)

    cleaned = []
    seen_dois = set()
    seen_titles = set()
    for p in papers:
        title = (p.get("title") or "").strip()
        if not title:
            continue
        doi = (p.get("doi") or "").lower().replace("https://doi.org/", "").strip()
        if (doi and doi in seen_dois) or title.lower() in seen_titles:
            continue
        if p.get("source") == "OpenAlex Otomatik":
            disc = infer_discipline(title, custom_disciplines)
            if not disc:
                continue
            p["discipline"] = disc
        cleaned.append(p)
        if doi:
            seen_dois.add(doi)
        seen_titles.add(title.lower())

    papers = cleaned
    added = 0
    for q in keywords:
        try:
            works = fetch_openalex(q)
        except Exception as exc:
            print(f"[WARN] Sorgu başarısız ({q}): {exc}")
            continue

        for w in works:
            title = (w.get("title") or "").strip()
            if not title:
                continue
            doi = (w.get("doi") or "").replace("https://doi.org/", "").strip()
            if (doi and doi.lower() in seen_dois) or title.lower() in seen_titles:
                continue

            disc = infer_discipline(title, custom_disciplines)
            if not disc:
                continue

            authors = [
                a["author"]["display_name"]
                for a in (w.get("authorships") or [])[:5]
                if a.get("author", {}).get("display_name")
            ]
            loc = w.get("primary_location") or {}
            src = (loc.get("source") or {}).get("display_name") or "OpenAlex"
            papers.insert(0, {
                "id": f"oa-{len(papers)+1}",
                "title": title,
                "authors": authors or ["Belirtilmemiş"],
                "year": w.get("publication_year") or datetime.date.today().year,
                "journal": src,
                "volume": "",
                "pages": "",
                "doi": doi,
                "url": w.get("doi") or w.get("id") or "",
                "discipline": disc,
                "abstract": f"Otomatik tarama sorgusu: {q}",
                "source": "OpenAlex Otomatik",
            })
            if doi:
                seen_dois.add(doi.lower())
            seen_titles.add(title.lower())
            added += 1

    data["papers"] = papers[:200]
    data["updatedAt"] = datetime.datetime.now().strftime("%d.%m.%Y")
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tamamlandı: {added} yeni yayın eklendi. Toplam temiz yayın: {len(data['papers'])}")


if __name__ == "__main__":
    main()
