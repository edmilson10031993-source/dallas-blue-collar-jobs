
import json
import os
import re
import urllib.request
from pathlib import Path

ARQUIVO_VAGAS = "filtered_jobs.json"
ARQUIVO_ENVIADAS = "sent_jobs.json"
LIMITE_ENVIO = 5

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

CLASSIFICACAO_B_ACEITA = (
    "cargo operacional; ausencia de experiencia nao confirmada"
)


def normalizar(texto):
    return re.sub(r"\s+", " ", str(texto or "").lower()).strip()


def local_dfw(localizacao):
    texto = normalizar(localizacao)

    estado_valido = (
        re.search(r"\btx\b", texto) is not None
        or "texas" in texto
    )

    cidade_valida = any(
        cidade in texto for cidade in CIDADES_DFW
    )

    return estado_valido and cidade_valida


def carregar_json(caminho, padrao):
    arquivo = Path(caminho)

    if not arquivo.exists():
        return padrao

    with open(arquivo, encoding="utf-8") as f:
        return json.load(f)


def salvar_historico(links):
    with open(ARQUIVO_ENVIADAS, "w", encoding="utf-8") as f:
        json.dump(
            sorted(links),
            f,
            ensure_ascii=False,
            indent=2
        )


def enviar_telegram(token, chat_id, mensagem):
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    dados = json.dumps({
        "chat_id": chat_id,
        "text": mensagem,
        "disable_web_page_preview": True
    }).encode("utf-8")

    requisicao = urllib.request.Request(
        url,
        data=dados,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        resultado = json.loads(
            resposta.read().decode("utf-8")
        )

    if not resultado.get("ok"):
        raise RuntimeError("O Telegram nao confirmou o envio.")

    return True


def montar_mensagem(vaga, numero):
    prioridade = normalizar(vaga.get("prioridade", "")).upper()

    return (
        "DALLAS BLUE COLLAR JOBS\n"
        f"VAGA NOVA - PRIORIDADE {prioridade} ({numero})\n\n"
        f"Cargo: {vaga.get('titulo', 'Nao informado')}\n"
        f"Empresa: {vaga.get('empresa', 'Nao informada')}\n"
        f"Localizacao: {vaga.get('localizacao', 'Nao informada')}\n"
        f"Pontuacao: {vaga.get('pontuacao', 0)}\n\n"
        f"Evidencia: {vaga.get('evidencia', 'Nao informada')}\n\n"
        f"Classificacao: {vaga.get('classificacao', 'Nao informada')}\n\n"
        f"Link:\n{vaga.get('link', '')}"
    )


def executar():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise SystemExit(
            "ERRO: secrets do Telegram nao configurados."
        )

    vagas = carregar_json(ARQUIVO_VAGAS, [])
    historico = set(carregar_json(ARQUIVO_ENVIADAS, []))

    prioridade_a = []
    prioridade_b = []
    links_processados = set()

    descartadas = 0

    for vaga in vagas:
        link = (vaga.get("link") or "").strip()

        if not link:
            descartadas += 1
            continue

        if link in historico or link in links_processados:
            descartadas += 1
            continue

        if not local_dfw(vaga.get("localizacao", "")):
            descartadas += 1
            continue

        prioridade = normalizar(
            vaga.get("prioridade", "")
        ).upper()

        classificacao = normalizar(
            vaga.get("classificacao", "")
        )

        if prioridade == "A":
            prioridade_a.append(vaga)
            links_processados.add(link)

        elif (
            prioridade == "B"
            and classificacao == CLASSIFICACAO_B_ACEITA
        ):
            prioridade_b.append(vaga)
            links_processados.add(link)

        else:
            descartadas += 1

    prioridade_a.sort(
        key=lambda vaga: int(vaga.get("pontuacao", 0)),
        reverse=True
    )

    prioridade_b.sort(
        key=lambda vaga: int(vaga.get("pontuacao", 0)),
        reverse=True
    )

    # Prioridade A sempre vem primeiro.
    # Vagas B completam as vagas restantes.
    candidatas = prioridade_a + prioridade_b

    selecionadas = candidatas[:LIMITE_ENVIO]

    print("========== RELATORIO DE ENVIO ==========")
    print(f"Prioridade A disponivel: {len(prioridade_a)}")
    print(f"Prioridade B disponivel: {len(prioridade_b)}")
    print(f"Vagas descartadas: {descartadas}")
    print(f"Total selecionado: {len(selecionadas)}")

    if not selecionadas:
        print("Nenhuma vaga nova elegivel para envio.")
        return

    enviadas = 0

    for numero, vaga in enumerate(selecionadas, start=1):
        mensagem = montar_mensagem(vaga, numero)

        try:
            enviar_telegram(token, chat_id, mensagem)

            link = vaga["link"].strip()
            historico.add(link)

            # Salva cada envio individualmente para evitar duplicatas.
            salvar_historico(historico)

            enviadas += 1

            print(
                f"Enviada: {vaga.get('titulo')} "
                f"| Prioridade {vaga.get('prioridade')}"
            )

        except Exception as erro:
            print(
                f"ERRO ao enviar "
                f"{vaga.get('titulo')}: {erro}"
            )
            raise

    print("========================================")
    print(f"Total enviado com sucesso: {enviadas}")


if __name__ == "__main__":
    executar()
