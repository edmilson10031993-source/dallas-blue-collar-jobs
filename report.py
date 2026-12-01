
import json
import re
from pathlib import Path


ENTRADA = "filtered_jobs.json"
SAIDA = "top5_priority_a.txt"

CIDADES_DFW = [
    "dallas", "fort worth", "arlington", "plano",
    "irving", "garland", "frisco", "mckinney",
    "denton", "mesquite", "carrollton", "richardson",
    "grand prairie", "lewisville", "allen", "mansfield",
    "euless", "bedford", "grapevine", "flower mound",
    "southlake", "keller", "wylie", "rowlett",
    "rockwall", "burleson", "desoto", "cedar hill",
    "haltom city", "north richland hills"
]


def normalizar(texto):
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def local_dfw(localizacao):
    texto = normalizar(localizacao)

    if not re.search(r"\btx\b|\btexas\b", texto):
        return False

    return any(
        re.search(r"\b" + re.escape(cidade) + r"\b", texto)
        for cidade in CIDADES_DFW
    )


def executar():
    caminho = Path(ENTRADA)

    if not caminho.exists():
        raise SystemExit("ERRO: filtered_jobs.json nao encontrado.")

    with open(caminho, encoding="utf-8") as arquivo:
        vagas = json.load(arquivo)

    prioridade_a = [
        vaga for vaga in vagas
        if vaga.get("prioridade") == "A"
        and local_dfw(vaga.get("localizacao", ""))
        and vaga.get("link")
    ]

    # Remover duplicatas por link
    unicas = []
    links = set()

    for vaga in prioridade_a:
        link = vaga.get("link", "").strip()

        if link and link not in links:
            links.add(link)
            unicas.append(vaga)

    # Ordenar por pontuacao
    unicas.sort(
        key=lambda vaga: int(vaga.get("pontuacao", 0)),
        reverse=True
    )

    selecionadas = unicas[:5]

    linhas = [
        "DALLAS BLUE COLLAR JOBS",
        "RELATORIO DAS 5 MELHORES VAGAS - PRIORIDADE A",
        "",
        f"Total de vagas A validas em DFW: {len(unicas)}",
        f"Vagas selecionadas: {len(selecionadas)}",
        ""
    ]

    if not selecionadas:
        linhas.append("Nenhuma vaga A valida encontrada.")
    
    for indice, vaga in enumerate(selecionadas, start=1):
        linhas.extend([
            "=" * 45,
            f"VAGA {indice}",
            f"Cargo: {vaga.get('titulo', '')}",
            f"Empresa: {vaga.get('empresa', '')}",
            f"Localizacao: {vaga.get('localizacao', '')}",
            f"Pontuacao: {vaga.get('pontuacao', 0)}",
            f"Classificacao: {vaga.get('classificacao', '')}",
            f"Evidencia: {vaga.get('evidencia', '')}",
            f"Link: {vaga.get('link', '')}",
            "Descricao:",
            (vaga.get("descricao", "") or "")[:1200],
            ""
        ])

    conteudo = "\n".join(linhas)

    with open(SAIDA, "w", encoding="utf-8") as arquivo:
        arquivo.write(conteudo)

    print(conteudo)
    print(f"\nRelatorio salvo em: {SAIDA}")


if __name__ == "__main__":
    executar()
