
import json
import re
from pathlib import Path


ARQUIVO_ENTRADA = "jobs_found.json"
ARQUIVO_SELECIONADAS = "filtered_jobs.json"
ARQUIVO_EXCLUIDAS = "excluded_jobs.json"


# Cargos operacionais relevantes para o projeto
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


# Cargos que não fazem parte do objetivo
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


# Expressões que comprovam que a experiência não é exigida
TERMOS_SEM_EXPERIENCIA = [
    "no experience required",
    "no experience necessary",
    "no prior experience required",
    "no previous experience required",
    "experience not required",
    "no previous experience necessary",
    "no prior experience necessary",
    "no experience needed"
]


# Expressões de treinamento diretamente oferecido pela empresa
TERMOS_TREINAMENTO = [
    "we will train",
    "we'll train",
    "will train the right candidate",
    "training will be provided",
    "training provided for this role",
    "paid training provided",
    "on-the-job training provided",
    "on the job training provided",
    "full training provided",
    "no experience needed, training provided"
]


# Requisitos explícitos de experiência mínima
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
    r"\b\d+\+ years? experience required\b"
]


# Linguagem que indica preferência, não obrigação
TERMOS_PREFERENCIA = [
    "preferred",
    "preferably",
    "preferred but not required",
    "a plus",
    "nice to have",
    "desired",
    "ideally",
    "is a plus",
    "not required"
]


def normalizar(texto):
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def contem_termo(texto, termos):
    return any(termo in texto for termo in termos)


def dividir_frases(texto):
    return re.split(r"(?<=[.!?;])\s+|\n+", texto)


def encontrar_requisito_obrigatorio(texto):
    frases = dividir_frases(texto)

    for frase in frases:
        frase = normalizar(frase)

        tem_experiencia = any(
            re.search(padrao, frase)
            for padrao in PADROES_EXPERIENCIA_OBRIGATORIA
        )

        if not tem_experiencia:
            continue

        if contem_termo(frase, TERMOS_PREFERENCIA):
            continue

        return frase

    return None


def encontrar_evidencia_sem_experiencia(texto):
    frases = dividir_frases(texto)

    for frase in frases:
        frase = normalizar(frase)

        if contem_termo(frase, TERMOS_SEM_EXPERIENCIA):
            return frase

        if contem_termo(frase, TERMOS_TREINAMENTO):
            return frase

    return None


def classificar_vaga(vaga):
    titulo = normalizar(vaga.get("titulo", ""))
    descricao = normalizar(vaga.get("descricao", ""))

    # A exclusão é aplicada ao título para evitar eliminar
    # uma vaga operacional por palavras incidentais na descrição.
    if contem_termo(titulo, PALAVRAS_EXCLUSAO):
        resultado = vaga.copy()
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo fora do perfil operacional"
        return resultado

    if not contem_termo(titulo, PALAVRAS_OPERACIONAIS):
        resultado = vaga.copy()
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo operacional nao identificado"
        return resultado

    texto_completo = titulo + ". " + descricao

    requisito = encontrar_requisito_obrigatorio(texto_completo)
    evidencia = encontrar_evidencia_sem_experiencia(texto_completo)

    resultado = vaga.copy()

    # Um requisito obrigatório prevalece sobre menções genéricas
    # a treinamento ou entry-level.
    if requisito:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = (
            "Experiencia minima obrigatoria identificada"
        )
        resultado["evidencia"] = requisito

    elif evidencia:
        resultado["prioridade"] = "A"
        resultado["classificacao"] = (
            "Anuncio indica ausencia de experiencia exigida "
            "ou treinamento oferecido"
        )
        resultado["evidencia"] = evidencia

    else:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = (
            "Cargo operacional; ausencia de experiencia nao confirmada"
        )
        resultado["evidencia"] = ""

    return resultado


def executar_filtro():
    caminho = Path(ARQUIVO_ENTRADA)

    if not caminho.exists():
        print(f"ERRO: arquivo {ARQUIVO_ENTRADA} nao encontrado.")
        return

    with open(caminho, "r", encoding="utf-8") as arquivo:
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

    selecionadas = prioridade_a + prioridade_b

    with open(ARQUIVO_SELECIONADAS, "w", encoding="utf-8") as arquivo:
        json.dump(
            selecionadas,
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

    print()
    print("========== RESULTADO DOS FILTROS ==========")
    print(f"Vagas recebidas: {len(vagas)}")
    print(f"Prioridade A: {len(prioridade_a)}")
    print(f"Prioridade B: {len(prioridade_b)}")
    print(f"Prioridade C - excluidas: {len(prioridade_c)}")
    print(f"Vagas selecionadas: {len(selecionadas)}")
    print()

    print("========== PRIORIDADE A ==========")

    for vaga in prioridade_a:
        print(f"Cargo: {vaga.get('titulo')}")
        print(f"Empresa: {vaga.get('empresa')}")
        print(f"Local: {vaga.get('localizacao')}")
        print(f"Evidencia: {vaga.get('evidencia')}")
        print(f"Link: {vaga.get('link')}")
        print("-" * 40)

    print()
    print(f"Arquivos gerados: {ARQUIVO_SELECIONADAS} e {ARQUIVO_EXCLUIDAS}")


if __name__ == "__main__":
    executar_filtro()
