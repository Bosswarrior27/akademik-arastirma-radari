"""OpenAlex API üzerinden günlük güncel akademik yayın tarayıcı."""
import datetime
import json
import pathlib
import urllib.parse
import urllib.request

DATA_FILE = pathlib.Path("literatur.json")


def infer_discipline(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("feminis", "gender", "social reproduction", "care work")):
        return "Feminist Coğrafya"
    if any(k in t for k in ("psycholog", "attachment", "well-being", "comfort")):
        return "Çevre Psikolojisi"
    if any(k in t for k in ("philosoph", "epistemolog", "ontolog", "theory")):
        return "Coğrafya Felsefesi"
    return "Ekonomi Coğrafyası"


def fetch_openalex(query: str, per_page: int = 6):
    params = urllib.parse.urlencode({
        "search": query,
        "filter": "from_publication_date:2024-01-01",
        "sort": "publication_date:desc",
        "per-page": per_page,
    })
    url = f"https://api.openalex.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "AkademikArastirmaRadari/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8")).get("results", [])


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    papers = data.get("papers", [])
    keywords = data.get("keywords", [])

    existing_dois = {
        (p.get("doi") or "").lower().replace("https://doi.org/", "").strip()
        for p in papers if p.get("doi")
    }
    existing_titles = {(p.get("title") or "").lower().strip() for p in papers}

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
            if (doi and doi.lower() in existing_dois) or title.lower() in existing_titles:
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
                "discipline": infer_discipline(title + " " + q),
                "abstract": f"Otomatik tarama sorgusu: {q}",
                "source": "OpenAlex Otomatik",
            })
            if doi:
                existing_dois.add(doi.lower())
            existing_titles.add(title.lower())
            added += 1

    data["papers"] = papers[:150]
    data["updatedAt"] = datetime.datetime.now().strftime("%d.%m.%Y")
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tamamlandı: {added} yeni yayın eklendi. Toplam: {len(data['papers'])}")


if __name__ == "__main__":
    main()
