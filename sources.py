
import json
import urllib.request
import urllib.error
from html import unescape

DFW_CITIES = [
    "dallas", "fort worth", "arlington", "plano",
    "irving", "garland", "frisco", "mckinney",
    "denton", "mesquite", "carrollton", "richardson",
    "grand prairie", "lewisville", "allen", "mansfield",
    "euless", "bedford", "grapevine", "flower mound",
    "southlake", "keller", "wylie", "rowlett",
    "rockwall", "burleson", "desoto", "cedar hill",
    "haltom city", "north richland hills"
]


def consultar_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "DallasBlueCollarJobs/1.0",
            "Accept": "application/json"
        }
    )

    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def localizacao_dfw(location):
    texto = (location or "").lower()

    if "texas" in texto or "tx" in texto:
        return any(city in texto for city in DFW_CITIES) or \
               "dallas-fort worth" in texto

    return any(city in texto for city in DFW_CITIES)


def buscar_lever(sites):
    vagas = []

    for site in sites:
        try:
            url = f"https://api.lever.co/v0/postings/{site}?mode=json"
            dados = consultar_json(url)

            for job in dados:
                categorias = job.get("categories") or {}
                location = categorias.get("location", "")

                if not localizacao_dfw(location):
                    continue

                vagas.append({
                    "title": job.get("text", ""),
                    "company_board": site,
                    "location": location,
                    "description": job.get("descriptionPlain", ""),
                    "url": job.get("hostedUrl", ""),
                    "apply_url": job.get("applyUrl", ""),
                    "source": "Lever",
                    "published": job.get("createdAt")
                })

            print(f"Lever {site}: consulta concluida")

        except Exception as erro:
            print(f"Lever {site}: ERRO - {erro}")

    return vagas


def buscar_ashby(boards):
    vagas = []

    for board in boards:
        try:
            url = (
                "https://api.ashbyhq.com/posting-api/"
                f"job-board/{board}?includeCompensation=true"
            )

            dados = consultar_json(url)

            for job in dados.get("jobs", []):
                if not job.get("isListed", True):
                    continue

                locations = [job.get("location", "")]

                for secondary in job.get("secondaryLocations", []):
                    locations.append(secondary.get("location", ""))

                local = next(
                    (loc for loc in locations if localizacao_dfw(loc)),
                    None
                )

                if not local:
                    continue

                compensation = job.get("compensation") or {}

                vagas.append({
                    "title": job.get("title", ""),
                    "company_board": board,
                    "location": local,
                    "description": job.get("descriptionPlain", ""),
                    "url": job.get("jobUrl", ""),
                    "apply_url": job.get("applyUrl", ""),
                    "salary": compensation.get(
                        "scrapeableCompensationSalarySummary", ""
                    ),
                    "source": "Ashby",
                    "published": job.get("publishedAt")
                })

            print(f"Ashby {board}: consulta concluida")

        except Exception as erro:
            print(f"Ashby {board}: ERRO - {erro}")

    return vagas


def main():
    with open("boards.json", "r", encoding="utf-8") as arquivo:
        boards = json.load(arquivo)

    vagas = []

    vagas.extend(buscar_lever(boards.get("lever", [])))
    vagas.extend(buscar_ashby(boards.get("ashby", [])))

    # Remove duplicatas por link
    unicas = {}
    for vaga in vagas:
        link = vaga.get("apply_url") or vaga.get("url")
        if link:
            unicas[link] = vaga

    vagas = list(unicas.values())

    with open("jobs_found.json", "w", encoding="utf-8") as arquivo:
        json.dump(vagas, arquivo, indent=2, ensure_ascii=False)

    print("\n========== RESULTADO ==========")
    print(f"Vagas encontradas na regiao DFW: {len(vagas)}")

    for vaga in vagas[:15]:
        print("\n------------------------------")
        print("Empresa/portal:", vaga["company_board"])
        print("Cargo:", vaga["title"])
        print("Local:", vaga["location"])
        print("Fonte:", vaga["source"])
        print("Link:", vaga["url"])

    print("\nArquivo jobs_found.json criado.")


if __name__ == "__main__":
    main()
