
import json
import os
import urllib.request
import urllib.error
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


def local_dfw(localizacao):
    texto = (localizacao or "").lower()

    if not any(estado in texto for estado in ["tx", "texas"]):
        return False

    return any(cidade in texto for cidade in CIDADES_DFW)


def carregar_json(caminho, padrao):
    arquivo = Path(caminho)

    if not arquivo.exists():
        return padrao

    with open(arquivo, encoding="utf-8") as f:
        return json.load(f)


def salvar_historico(links):
    with open(ARQUIVO_ENVIADAS, "w", encoding="utf-8") as f:
        json.dump(sorted(links), f, ensure_ascii=False, indent=2)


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
        resultado = json.loads(resposta.read().decode("utf-8"))

    if not resultado.get("ok"):
        raise RuntimeError("O Telegram nao confirmou o envio.")

    return True


def montar_mensagem(vaga, numero):
    return (
        "DALLAS BLUE COLLAR JOBS\n"
        f"VAGA NOVA - PRIORIDADE A ({numero})\n\n"
        f"Cargo: {vaga.get('titulo', 'Nao informado')}\n"
        f"Empresa: {vaga.get('empresa', 'Nao informada')}\n"
        f"Localizacao: {vaga.get('localizacao', 'Nao informada')}\n"
        f"Pontuacao: {vaga.get('pontuacao', 0)}\n\n"
        f"Evidencia: {vaga.get('evidencia', 'Nao informada')}\n\n"
        f"Link:\n{vaga.get('link', '')}"
    )


def executar():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise SystemExit("ERRO: secrets do Telegram nao configurados.")

    vagas = carregar_json(ARQUIVO_VAGAS, [])
    historico = set(carregar_json(ARQUIVO_ENVIADAS, []))

    candidatas = []

    for vaga in vagas:
        link = (vaga.get("link") or "").strip()

        if (
            vaga.get("prioridade") == "A"
            and local_dfw(vaga.get("localizacao", ""))
            and link
            and link not in historico
        ):
            candidatas.append(vaga)

    candidatas.sort(
        key=lambda vaga: int(vaga.get("pontuacao", 0)),
        reverse=True
    )

    selecionadas = candidatas[:LIMITE_ENVIO]

    print(f"Vagas A validas encontradas: {len(candidatas)}")
    print(f"Vagas novas selecionadas: {len(selecionadas)}")

    if not selecionadas:
        print("Nenhuma vaga nova para enviar.")
        salvar_historico(historico)
        return

    enviadas = 0

    for numero, vaga in enumerate(selecionadas, start=1):
        mensagem = montar_mensagem(vaga, numero)

        try:
            enviar_telegram(token, chat_id, mensagem)

            historico.add(vaga["link"].strip())
            salvar_historico(historico)

            enviadas += 1
            print(f"Enviada: {vaga.get('titulo')}")

        except Exception as erro:
            print(f"ERRO ao enviar {vaga.get('titulo')}: {erro}")
            raise

    print(f"Total enviado com sucesso: {enviadas}")


if __name__ == "__main__":
    executar()
