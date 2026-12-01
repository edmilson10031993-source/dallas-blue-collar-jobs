
import json
import re
from pathlib import Path


ARQUIVO_ENTRADA = "jobs_found.json"
ARQUIVO_SELECIONADAS = "filtered_jobs.json"
ARQUIVO_EXCLUIDAS = "excluded_jobs.json"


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
    "inventory specialist",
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
    "warehouse driver",
    "commercial driver",
    "depot operator",
    "depot specialist",
    "shipping associate",
    "receiving associate",
    "quality inspector",
    "quality assurance inspector",
    "quality technician",
    "quality assurance technician",
    "field surveyor",
    "pipe table operator",
    "industrial hose fabricator",
    "wireman",
    "factory worker",
    "factory associate",
    "production associate",
    "process technician",
    "ehs technician",
    "driver"
]


# Cargos que devem ser excluidos pelo titulo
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
    "fulfillment center lead",
    "team lead",
    "general application",
    "factory advisor"
]


# Evidencias diretas de que experiencia anterior nao e exigida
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


# Evidencias de treinamento oferecido pela empresa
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


# Indicacoes de vaga de nivel inicial
TERMOS_ENTRY_LEVEL = [
    "entry-level",
    "entry level",
    "entrylevel",
    "beginner friendly",
    "suitable for beginners",
    "no experience needed"
]


# Requisitos de experiencia que impedem a classificacao A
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


# Requisitos profissionais que impedem a classificacao A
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


# Palavras que indicam preferencia, e nao obrigacao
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


def calcular_pontuacao(texto, evidencia):
    pontuacao = 0

    if contem_termo(texto, TERMOS_SEM_EXPERIENCIA):
        pontuacao += 100

    if "paid training" in texto or "paid training" in evidencia:
        pontuacao += 90
    elif contem_termo(texto, TERMOS_TREINAMENTO):
        pontuacao += 75

    if contem_termo(texto, TERMOS_ENTRY_LEVEL):
        pontuacao += 50

    # Cargos de entrada com treinamento tendem a ser mais acessiveis.
    if any(
        termo in texto
        for termo in [
            "warehouse associate",
            "material handler",
            "package handler",
            "production associate",
            "shipping associate",
            "receiving associate",
            "general labor",
            "order selector",
            "picker",
            "packer"
        ]
    ):
        pontuacao += 15

    return pontuacao


def classificar_vaga(vaga):
    titulo = normalizar(vaga.get("titulo", ""))
    descricao = normalizar(vaga.get("descricao", ""))
    texto_completo = titulo + ". " + descricao

    resultado = vaga.copy()
    resultado["pontuacao"] = 0
    resultado["evidencia"] = ""

    # Excluir cargos fora do objetivo
    if contem_termo(titulo, PALAVRAS_EXCLUSAO):
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo fora do perfil operacional"
        return resultado

    # Identificar cargos operacionais
    if not contem_termo(titulo, PALAVRAS_OPERACIONAIS):
        resultado["prioridade"] = "C"
        resultado["classificacao"] = "Cargo operacional nao identificado"
        return resultado

    requisito_experiencia = encontrar_requisito_obrigatorio(
        texto_completo,
        PADROES_EXPERIENCIA_OBRIGATORIA
    )

    requisito_licenca = encontrar_requisito_obrigatorio(
        texto_completo,
        PADROES_LICENCA_OBRIGATORIA
    )

    evidencia_sem_experiencia = encontrar_evidencia(
        texto_completo,
        TERMOS_SEM_EXPERIENCIA
    )

    evidencia_treinamento = encontrar_evidencia(
        texto_completo,
        TERMOS_TREINAMENTO
    )

    evidencia_entry_level = encontrar_evidencia(
        texto_completo,
        TERMOS_ENTRY_LEVEL
    )

    # Requisito obrigatorio prevalece sobre mencoes genericas.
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

    # A exige evidencia objetiva de acessibilidade para iniciantes.
    evidencia = (
        evidencia_sem_experiencia
        or evidencia_treinamento
        or evidencia_entry_level
    )

    if evidencia:
        resultado["prioridade"] = "A"
        resultado["classificacao"] = (
            "Anuncio indica vaga de entrada, ausencia de experiencia "
            "exigida ou treinamento oferecido"
        )
        resultado["evidencia"] = evidencia
        resultado["pontuacao"] = calcular_pontuacao(
            texto_completo,
            evidencia
        )
    else:
        resultado["prioridade"] = "B"
        resultado["classificacao"] = (
            "Cargo operacional; ausencia de experiencia nao confirmada"
        )

    return resultado


def executar_filtro():
    caminho = Path(ARQUIVO_ENTRADA)

    if not caminho.exists():
        print(f"ERRO: arquivo {ARQUIVO_ENTRADA} nao encontrado.")
        raise SystemExit(1)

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

    # As melhores vagas A aparecem primeiro.
    prioridade_a.sort(
        key=lambda vaga: vaga.get("pontuacao", 0),
        reverse=True
    )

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
    print(f"Total selecionado: {len(selecionadas)}")
    print()

    print("========== RANKING PRIORIDADE A ==========")

    for indice, vaga in enumerate(prioridade_a, start=1):
        print(f"{indice}. {vaga.get('titulo')}")
        print(f"   Empresa: {vaga.get('empresa')}")
        print(f"   Local: {vaga.get('localizacao')}")
        print(f"   Pontuacao: {vaga.get('pontuacao')}")
        print(f"   Evidencia: {vaga.get('evidencia')}")
        print(f"   Link: {vaga.get('link')}")
        print("-" * 50)

    print()
    print("Arquivos gerados:")
    print(ARQUIVO_SELECIONADAS)
    print(ARQUIVO_EXCLUIDAS)


if __name__ == "__main__":
    executar_filtro()
