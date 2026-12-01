
import json
import re
from pathlib import Path

ARQUIVO_ENTRADA = "jobs_found.json"
ARQUIVO_SELECIONADAS = "filtered_jobs.json"
ARQUIVO_EXCLUIDAS = "excluded_jobs.json"

PALAVRAS_OPERACIONAIS = [
    "warehouse", "material handler", "package handler",
    "picker", "packer", "order selector", "order picker",
    "shipping", "receiving", "inventory associate",
    "inventory clerk", "inventory specialist", "forklift",
    "production", "manufacturing", "assembly", "assembler",
    "machinist", "machine operator", "production operator",
    "mechanic", "maintenance", "maintenance helper",
    "facilities technician", "equipment technician",
    "electrical technician", "field technician",
    "general labor", "laborer", "construction",
    "electrician", "plumber", "installer", "janitor",
    "cleaner", "housekeeping", "groundskeeper",
    "landscaping", "delivery driver", "truck driver",
    "box truck driver", "warehouse driver",
    "commercial driver", "depot operator",
    "depot specialist", "shipping associate",
    "receiving associate", "quality inspector",
    "quality assurance inspector", "quality technician",
    "quality assurance technician", "field surveyor",
    "pipe table operator", "industrial hose fabricator",
    "wireman", "factory worker", "factory associate",
    "production associate", "process technician",
    "ehs technician", "driver"
]

PALAVRAS_EXCLUSAO = [
    "account manager", "sales", "sales representative",
    "business development", "project manager",
    "program manager", "area manager", "operations manager",
    "warehouse manager", "supervisor", "director",
    "vice president", "software", "developer", "engineer",
    "data analyst", "data assessment", "human resources",
    "recruiter", "marketing", "customer success",
    "customer service", "administrative", "administrator",
    "coordinator", "licensed aircraft engineer",
    "journeyman electrician", "crew lead", "shift lead",
    "fulfillment center lead", "team lead",
    "general application", "factory advisor"
]

TERMOS_SEM_EXPERIENCIA = [
    "no experience required",
    "no experience necessary",
    "no prior experience required",
    "no previous experience required",
    "experience not required",
    "no previous experience necessary",
    "no prior experience necessary",
    "no experience needed",
    "no work experience required",
    "no prior work experience",
    "experience is not required",
    "previous experience is not required"
]

TERMOS_TREINAMENTO = [
    "we will train",
    "we'll train",
    "will train the right candidate",
    "training will be provided",
    "training provided for this role",
    "paid training provided",
    "paid training",
    "on-the-job training provided",
    "on the job training provided",
    "full training provided",
    "company provided training",
    "company-provided training",
    "we provide training",
    "training is provided",
    "no experience needed, training provided"
]

# Expressões que descrevem a própria vaga como entry-level.
# A palavra entry-level isolada nao e suficiente.
TERMOS_ENTRY_LEVEL = [
    "this is an entry-level role",
    "this is an on-site, entry-level role",
    "this is an onsite, entry-level role",
    "entry-level position",
    "entry level position",
    "entry-level opportunity",
    "entry level opportunity",
    "entry-level role",
    "entry level role",
    "entry-level job",
    "entry level job"
]

PADROES_EXPERIENCIA_OBRIGATORIA = [
    r"\bminimum of \d+ years? of experience\b",
    r"\bat least \d+ years? of experience\b",
    r"\brequires? \d+ years? of experience\b",
    r"\bmust have \d+ years? of experience\b",
    r"\b\d+\+ years? of experience required\b",
    r"\b\d+ years? of experience is required\b",
    r"\bminimum \d+ years? experience\b",
    r"\b\d+ years? minimum experience\b",
    r"\bminimum of \d+ years? experience\b",
    r"\b\d+\+ years? experience required\b",
    r"\bminimum of one year of experience\b",
    r"\bat least one year of experience\b",
    r"\bminimum of two years of experience\b",
    r"\bat least two years of experience\b"
]

PADROES_LICENCA_OBRIGATORIA = [
    r"\bcdl required\b",
    r"\bmust have (a )?cdl\b",
    r"\bvalid cdl required\b",
    r"\bcommercial driver's license required\b",
    r"\bjourneyman license required\b",
    r"\belectrician license required\b",
    r"\blicensed electrician required\b",
    r"\bmust be a licensed electrician\b",
    r"\bepa certification required\b",
    r"\bcertification is required\b",
    r"\bcertification required\b",
    r"\blicense is required\b",
    r"\blicense required\b"
]

TERMOS_PREFERENCIA = [
    "preferred", "preferably", "preferred but not required",
    "a plus", "nice to have", "desired", "ideally",
    "is a plus", "not required"
]


def normalizar(texto):
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def contem_termo(texto, termos):
    return any(termo in texto for termo in termos)


def dividir_frases(texto):
    return re.split(r"(?<=[.!?;])\s+|\n+", texto)


def encontrar_requisito_obrigatorio(texto, padroes):
    for frase in dividir_frases(texto):
        frase = normalizar(frase)

        if contem_termo(frase, TERMOS_PREFERENCIA):
            continue

        for padrao in padroes:
            if re.search(padrao, frase):
                return frase

    return None


def encontrar_evidencia(texto, termos):
    for frase in dividir_frases(texto):
        frase = normalizar(frase)

        if contem_termo(frase, termos):
            return frase

    return None


def calcular_pontuacao(texto):
    pontuacao = 0

    if contem_termo(texto, TERMOS_SEM_EXPERIENCIA):
        pontuacao += 100

    if "paid training" in texto:
        pontuacao += 90
    elif contem_termo(texto, TERMOS_TREINAMENTO):
        pontuacao += 75

    if contem_termo(texto, TERMOS_ENTRY_LEVEL):
        pontuacao += 50

    if any(termo in texto for termo in [
        "warehouse associate", "material handler",
        "package handler", "production associate",
        "shipping associate", "receiving associate",
        "general labor", "order selector", "picker", "packer"
    ]):
        pontuacao += 15

    return pontuacao


def classificar_vaga(vaga):
    titulo = normalizar(vaga.get("titulo", ""))
    descricao = normalizar(vaga.get("descricao", ""))
    texto = titulo + ". " + descricao

    resultado = vaga.copy()
    resultado["pontuacao"] = 0
    resultado["evidencia"] = ""

    if contem_termo(titulo, PALAVRAS_EXCLUSAO):
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo fora do perfil operacional"
        return resultado

    if not contem_termo(titulo, PALAVRAS_OPERACIONAIS):
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo operacional nao identificado"
        return resultado

    requisito_experiencia = encontrar_requisito_obrigatorio(
        texto, PADROES_EXPERIENCIA_OBRIGATORIA
    )

    requisito_licenca = encontrar_requisito_obrigatorio(
        texto, PADROES_LICENCA_OBRIGATORIA
    )

    if requisito_experiencia:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = "Experiencia minima obrigatoria identificada"
        resultado["evidencia"] = requisito_experiencia
        return resultado

    if requisito_licenca:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = "Licenca ou certificacao obrigatoria identificada"
        resultado["evidencia"] = requisito_licenca
        return resultado

    evidencia = (
        encontrar_evidencia(texto, TERMOS_SEM_EXPERIENCIA)
        or encontrar_evidencia(texto, TERMOS_TREINAMENTO)
        or encontrar_evidencia(texto, TERMOS_ENTRY_LEVEL)
    )

    if evidencia:
        resultado["prioridade"] = "A"
        resultado["classificacao"] = "Evidencia objetiva de vaga acessivel a iniciantes"
        resultado["evidencia"] = evidencia
        resultado["pontuacao"] = calcular_pontuacao(texto)
    else:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = "Cargo operacional; ausencia de experiencia nao confirmada"

    return resultado


def executar_filtro():
    caminho = Path(ARQUIVO_ENTRADA)

    if not caminho.exists():
        raise SystemExit(f"ERRO: {ARQUIVO_ENTRADA} nao encontrado.")

    with open(caminho, encoding="utf-8") as arquivo:
        vagas = json.load(arquivo)

    prioridade_a = []
    prioridade_b = []
    prioridade_c = []

    for vaga in vagas:
        resultado = classificar_vaga(vaga)

        if resultado["prioridade"] == "A":
            prioridade_a.append(resultado)
        elif resultado["prioridade"] == "B":
            prioridade_b.append(resultado)
        else:
            prioridade_c.append(resultado)

    prioridade_a.sort(
        key=lambda vaga: vaga.get("pontuacao", 0),
        reverse=True
    )

    with open(ARQUIVO_SELECIONADAS, "w", encoding="utf-8") as arquivo:
        json.dump(
            prioridade_a + prioridade_b,
            arquivo,
            ensure_ascii=False,
            indent=2
        )

    with open(ARQUIVO_EXCLUIDAS, "w", encoding="utf-8") as arquivo:
        json.dump(
            prioridade_c,
            arquivo,
            ensure_ascii=False,
            indent=2
        )

    print("========== RESULTADO ==========")
    print(f"Vagas recebidas: {len(vagas)}")
    print(f"Prioridade A: {len(prioridade_a)}")
    print(f"Prioridade B: {len(prioridade_b)}")
    print(f"Prioridade C: {len(prioridade_c)}")

    print("\n========== PRIORIDADE A ==========")
    for vaga in prioridade_a:
        print(
            vaga.get("titulo"),
            "|",
            vaga.get("empresa"),
            "| Pontuacao:",
            vaga.get("pontuacao"),
            "|",
            vaga.get("link")
        )


if __name__ == "__main__":
    executar_filtro()
