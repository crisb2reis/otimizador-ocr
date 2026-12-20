"""
Lê todas as imagens (tickets / NF) de uma pasta e gera um CSV para conferência.

Uso:
    export ANTHROPIC_API_KEY=...
    python extrair.py                       # lê ./entrada e grava ./saida/lancamentos.csv
    python extrair.py minha_pasta saida.csv # caminhos customizados
"""

import base64
import csv
import json
import mimetypes
import re
import sys
from pathlib import Path

import anthropic

# Estratégia de custo: o modelo barato lê todas as fotos.
# Só as que ele deixar campos vazios ou com observação vão para o modelo forte.
MODELO_BARATO = "claude-haiku-5-5"
MODELO_FORTE = "claude-sonnet-5-5"
EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

CAMPOS = [
    "arquivo", "tipo", "data", "valor", "forma_pagamento",
    "fornecedor", "cnpj", "numero_nf", "observacao", "modelo",
]

PROMPT = """Você está lendo a foto de um ticket de pagamento ou de uma nota fiscal.
Extraia os dados e responda APENAS com um JSON válido, sem texto extra, neste formato:

{
  "tipo": "ticket" | "nota_fiscal" | "outro",
  "data": "DD/MM/AAAA" ou null,
  "valor": número com ponto decimal (valor PAGO, não troco) ou null,
  "forma_pagamento": "PIX" | "DEBITO" | "CREDITO" | "DINHEIRO" | "OUTRA" ou null,
  "fornecedor": nome do estabelecimento ou null,
  "cnpj": "00.000.000/0000-00" ou null,
  "numero_nf": número da nota ou null,
  "observacao": texto curto se algo estiver ilegível, ambíguo ou faltando; senão ""
}

Regras:
- Se não tiver certeza de um campo, use null e explique em "observacao". Não invente dados.
- Em caso de parcelamento no crédito, registre o valor total e informe em "observacao".
"""


def ler_imagem(caminho: Path) -> tuple[str, str]:
    tipo = mimetypes.guess_type(caminho.name)[0] or "image/jpeg"
    dados = base64.standard_b64encode(caminho.read_bytes()).decode("ascii")
    return dados, tipo


def extrair_json(texto: str) -> dict:
    """Pega o primeiro objeto JSON da resposta, mesmo que venha com cercas de markdown."""
    m = re.search(r"\{.*\}", texto, re.DOTALL)
    if not m:
        raise ValueError(f"Resposta sem JSON: {texto[:200]}")
    return json.loads(m.group(0))


def chamar_modelo(cliente: anthropic.Anthropic, modelo: str, dados: str, tipo: str) -> dict:
    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=800,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": tipo, "data": dados}},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )
    texto = "".join(b.text for b in resposta.content if b.type == "text")
    return extrair_json(texto)


def precisa_revisao(registro: dict) -> bool:
    """Escala para o modelo forte se faltar campo essencial ou houver dúvida."""
    essenciais = ("data", "valor", "forma_pagamento")
    return any(not registro.get(c) for c in essenciais) or bool(registro.get("observacao"))


def processar_imagem(cliente: anthropic.Anthropic, caminho: Path) -> dict:
    dados, tipo = ler_imagem(caminho)
    registro = chamar_modelo(cliente, MODELO_BARATO, dados, tipo)
    modelo_usado = MODELO_BARATO

    if precisa_revisao(registro):
        registro = chamar_modelo(cliente, MODELO_FORTE, dados, tipo)
        modelo_usado = MODELO_FORTE

    registro["arquivo"] = caminho.name
    registro["modelo"] = modelo_usado
    return registro


def main() -> None:
    pasta = Path(sys.argv[1] if len(sys.argv) > 1 else "entrada")
    saida = Path(sys.argv[2] if len(sys.argv) > 2 else "saida/lancamentos.csv")

    imagens = sorted(p for p in pasta.iterdir() if p.suffix.lower() in EXTENSOES)
    if not imagens:
        sys.exit(f"Nenhuma imagem encontrada em {pasta}/")

    cliente = anthropic.Anthropic()
    saida.parent.mkdir(parents=True, exist_ok=True)

    with saida.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";", extrasaction="ignore")
        escritor.writeheader()
        for i, img in enumerate(imagens, 1):
            print(f"[{i}/{len(imagens)}] {img.name} ...", end=" ", flush=True)
            try:
                registro = processar_imagem(cliente, img)
                print("ok")
            except Exception as e:  # uma foto ruim não pode parar o lote
                registro = {"arquivo": img.name, "observacao": f"ERRO: {e}"}
                print("ERRO")
            escritor.writerow({k: registro.get(k) for k in CAMPOS})

    print(f"\nPlanilha gerada: {saida}")


if __name__ == "__main__":
    main()
