
import os
import json
import urllib.request
import urllib.parse

def enviar_mensagem():
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    mensagem = (
        "DALLAS BLUE COLLAR JOBS\n\n"
        "Sistema inicializado com sucesso!\n\n"
        "O monitor de empregos Dallas-Fort Worth "
        "esta sendo configurado.\n\n"
        "Prioridade: Entry-level e sem experiencia."
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    dados = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": mensagem
    }).encode("utf-8")

    requisicao = urllib.request.Request(
        url,
        data=dados,
        method="POST"
    )

    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        resultado = json.loads(resposta.read().decode("utf-8"))

    if not resultado.get("ok"):
        raise RuntimeError(f"Telegram retornou erro: {resultado}")

    print("Mensagem enviada com sucesso!")

if __name__ == "__main__":
    enviar_mensagem()
