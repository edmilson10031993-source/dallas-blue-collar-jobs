
import json
import re
from pathlib import Path


ARQUIVO_ENTRADA = "jobs_found.json"
ARQUIVO_SAIDA = "filtered_jobs.json"


# Cargos operacionais que interessam ao projeto
PALAVRAS_OPERACIONAIS = [
    "warehouse",
    "material handler",
    "package handler",
    "picker",
    "packer",
    "order selector",
    "order picker",
    "shipping",
    "receiving",
    "inventory associate",
    "inventory clerk",
    "forklift",
    "production",
    "manufacturing",
    "assembly",
    "assembler",
    "machinist",
    "machine operator",
    "production operator",
    "mechanic",
    "maintenance",
    "maintenance helper",
    "facilities technician",
    "equipment technician",
    "electrical technician",
    "field technician",
    "general labor",
    "laborer",
    "construction",
    "electrician",
    "plumber",
    "installer",
    "janitor",
    "cleaner",
    "housekeeping",
    "groundskeeper",
    "landscaping",
    "delivery driver",
    "truck driver",
    "box truck driver",
    "commercial driver",
    "depot operator",
    "depot specialist",
    "shipping associate",
    "receiving associate",
    "quality inspector",
    "quality assurance inspector",
    "quality technician",
    "field surveyor"
]


# Cargos e funções que não fazem parte do objetivo
PALAVRAS_EXCLUSAO = [
    "account manager",
    "sales",
    "sales representative",
    "business development",
    "project manager",
    "program manager",
    "area manager",
    "operations manager",
    "warehouse manager",
    "supervisor",
    "director",
    "vice president",
    "software",
    "developer",
    "engineer",
    "data analyst",
    "data assessment",
    "human resources",
    "hr ",
    "recruiter",
    "marketing",
    "customer success",
    "customer service",
    "administrative",
    "administrator",
    "coordinator",
    "licensed aircraft engineer",
    "journeyman electrician",
    "crew lead",
    "shift lead",
    "fulfillment center lead"
]


# Evidências de que a empresa aceita iniciantes
TERMOS_SEM_EXPERIENCIA = [
    "no experience required",
    "no experience necessary",
    "no prior experience required",
    "no previous experience required",
    "entry-level",
    "entry level",
    "will train",
    "willing to train",
    "training provided",
    "paid training",
    "training will be provided",
    "experience not required",
    "beginner",
    "beginners welcome"
]


# Indicações de experiência mínima exigida
PADROES_EXPERIENCIA = [
    r"\bminimum of \d+ years? of experience\b",
    r"\b\d+\+ years? of experience\b",
    r"\bat least \d+ years? of experience\b",
    r"\brequires? \d+ years? of experience\b",
    r"\bminimum \d+ years? experience\b",
    r"\b\d+ years? minimum experience\b",
    r"\bmust have \d+ years? of experience\b"
]


def normalizar(texto):
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def contem_termo(texto, termos):
    return any(termo in texto for termo in termos)


def experiencia_exigida(texto):
    return any(
        re.search(padrao, texto)
        for padrao in PADROES_EXPERIENCIA
    )


def classificar_vaga(vaga):
    titulo = normalizar(vaga.get("titulo", ""))
    descricao = normalizar(vaga.get("descricao", ""))

    texto_completo = titulo + " " + descricao

    # Primeiro, elimina cargos incompatíveis com o projeto
    if contem_termo(titulo, PALAVRAS_EXCLUSAO):
        return None

    # A vaga precisa ter relação com trabalho operacional
    if not contem_termo(titulo, PALAVRAS_OPERACIONAIS):
        return None

    exige_experiencia = experiencia_exigida(texto_completo)

    evidencia_sem_experiencia = contem_termo(
        texto_completo,
        TERMOS_SEM_EXPERIENCIA
    )

    vaga_classificada = vaga.copy()

    if evidencia_sem_experiencia and not exige_experiencia:
        vaga_classificada["prioridade"] = "A"
        vaga_classificada["classificacao"] = (
            "Evidencia de contratacao sem experiencia"
        )

    elif exige_experiencia:
        vaga_classificada["prioridade"] = "B"
        vaga_classificada["classificacao"] = (
            "Cargo operacional com experiencia minima mencionada"
        )

    else:
        vaga_classificada["prioridade"] = "B"
        vaga_classificada["classificacao"] = (
            "Cargo operacional; experiencia nao confirmada"
        )

    return vaga_classificada


def executar_filtro():
    caminho = Path(ARQUIVO_ENTRADA)

    if not caminho.exists():
        print(f"ERRO: arquivo {ARQUIVO_ENTRADA} nao encontrado.")
        return

    with open(caminho, "r", encoding="utf-8") as arquivo:
        vagas = json.load(arquivo)

    prioridade_a = []
    prioridade_b = []
    excluidas = 0

    for vaga in vagas:
        resultado = classificar_vaga(vaga)

        if resultado is None:
            excluidas += 1
            continue

        if resultado["prioridade"] == "A":
            prioridade_a.append(resultado)
        else:
            prioridade_b.append(resultado)

    vagas_filtradas = prioridade_a + prioridade_b

    with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as arquivo:
        json.dump(
            vagas_filtradas,
            arquivo,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("========== RESULTADO DOS FILTROS ==========")
    print(f"Vagas recebidas: {len(vagas)}")
    print(f"Prioridade A - sem experiencia confirmada: {len(prioridade_a)}")
    print(f"Prioridade B - experiencia nao confirmada ou exigida: {len(prioridade_b)}")
    print(f"Excluidas: {excluidas}")
    print(f"Total selecionado: {len(vagas_filtradas)}")
    print()

    print("========== PRIORIDADE A ==========")

    for vaga in prioridade_a:
        print(f"Cargo: {vaga.get('titulo')}")
        print(f"Empresa: {vaga.get('empresa')}")
        print(f"Local: {vaga.get('localizacao')}")
        print(f"Link: {vaga.get('link')}")
        print("-" * 40)

    print()
    print(f"Arquivo gerado: {ARQUIVO_SAIDA}")


if __name__ == "__main__":
    executar_filtro()
