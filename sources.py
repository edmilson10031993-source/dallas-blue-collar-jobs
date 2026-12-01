
import json
import urllib.request
import urllib.error
import re


# Cidades da regiao metropolitana de Dallas-Fort Worth
DFW_CITIES = [
    "dallas",
    "fort worth",
    "arlington",
    "plano",
    "irving",
    "garland",
    "frisco",
    "mckinney",
    "denton",
    "mesquite",
    "carrollton",
    "richardson",
    "grand prairie",
    "lewisville",
    "allen",
    "mansfield",
    "euless",
    "bedford",
    "grapevine",
    "flower mound",
    "southlake",
    "keller",
    "wylie",
    "rowlett",
    "rockwall",
    "burleson",
    "desoto",
    "cedar hill",
    "haltom city",
    "north richland hills"
]


LEVER_BOARDS = [
    "sunsrce",
    "spreetail",
    "tsmg"
]

ASHBY_BOARDS = [
    "t1energy",
    "distributor-wire-cable",
    "rarecandy",
    "isembard",
    "base-power",
    "cloudtrucks"
]


def consultar_json(url):
    requisicao = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 DallasBlueCollarJobs/1.0"
        }
    )

    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def localizacao_dfw(location):
    texto = (location or "").lower()

    # Exige identificacao explicita do Texas.
    # Isso evita aceitar cidades homonimas de outros estados.
    if not re.search(r"\btx\b|\btexas\b", texto):
        return False

    return any(cidade in texto for cidade in DFW_CITIES)


def buscar_lever(site):
    url = f"https://api.lever.co/v0/postings/{site}?mode=json"

    try:
        dados = consultar_json(url)
        vagas = []

        for vaga in dados:
            categorias = vaga.get("categories", {})

            localizacao = categorias.get("location", "")
            titulo = vaga.get("text", "Sem titulo")
            descricao = vaga.get("descriptionPlain", "")
            link = vaga.get("hostedUrl", "")

            if localizacao_dfw(localizacao):
                vagas.append({
                    "empresa": site,
                    "titulo": titulo,
                    "localizacao": localizacao,
                    "descricao": descricao,
                    "link": link,
                    "fonte": "Lever"
                })

        print(f"Lever {site}: {len(vagas)} vagas DFW")
        return vagas

    except Exception as erro:
        print(f"Lever {site}: ERRO - {erro}")
        return []


def buscar_ashby(board):
    url = (
        "https://api.ashbyhq.com/posting-api/job-board/"
        f"{board}?includeCompensation=true"
    )

    try:
        dados = consultar_json(url)
        vagas = []

        for vaga in dados.get("jobs", []):
            localizacao = vaga.get("location", "")
            titulo = vaga.get("title", "Sem titulo")
            descricao = vaga.get("descriptionPlain", "")
            link = vaga.get("jobUrl", "")

            if localizacao_dfw(localizacao):
                vagas.append({
                    "empresa": board,
                    "titulo": titulo,
                    "localizacao": localizacao,
                    "descricao": descricao,
                    "link": link,
                    "fonte": "Ashby"
                })

        print(f"Ashby {board}: {len(vagas)} vagas DFW")
        return vagas

    except Exception as erro:
        print(f"Ashby {board}: ERRO - {erro}")
        return []


def remover_duplicadas(vagas):
    resultado = []
    links_encontrados = set()

    for vaga in vagas:
        link = vaga.get("link", "").strip()

        if not link:
            continue

        if link not in links_encontrados:
            links_encontrados.add(link)
            resultado.append(vaga)

    return resultado


def executar_busca():
    todas_as_vagas = []

    print("Iniciando pesquisa de empregos em Dallas-Fort Worth...")
    print("Filtro geografico: cidades da regiao DFW, Texas.")
    print()

    for site in LEVER_BOARDS:
        todas_as_vagas.extend(buscar_lever(site))

    for board in ASHBY_BOARDS:
        todas_as_vagas.extend(buscar_ashby(board))

    vagas_unicas = remover_duplicadas(todas_as_vagas)

    with open("jobs_found.json", "w", encoding="utf-8") as arquivo:
        json.dump(
            vagas_unicas,
            arquivo,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========== RESULTADO ==========")
    print(f"Total de vagas encontradas: {len(vagas_unicas)}")
    print()

    for vaga in vagas_unicas[:20]:
        print(f"Empresa: {vaga['empresa']}")
        print(f"Cargo: {vaga['titulo']}")
        print(f"Local: {vaga['localizacao']}")
        print(f"Fonte: {vaga['fonte']}")
        print(f"Link: {vaga['link']}")
        print("-" * 50)


if __name__ == "__main__":
    executar_busca()
