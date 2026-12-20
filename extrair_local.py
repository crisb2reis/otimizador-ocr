"""
Lê as imagens (tickets / NFC-e) de uma pasta usando o Tesseract (OCR local, gratuito)
e gera um CSV para conferência. Nenhuma imagem sai do computador.

Uso:
    python3 extrair_local.py                       # lê ./entrada, grava ./saida/lancamentos_local.csv
    python3 extrair_local.py minha_pasta saida.csv
"""

import csv
import re
import subprocess
import sys
from pathlib import Path

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
CAMPOS = [
    "arquivo", "tipo", "data", "valor", "forma_pagamento",
    "fornecedor", "cnpj", "numero_nf", "observacao",
]

RE_DATA = re.compile(r"\b(\d{2}/\d{2}/\d{2,4})\b")
RE_CNPJ = re.compile(r"\b\d{2}\s?\.\s?\d{3}\s?\.\s?\d{3}\s?/\s?\d{4}\s?-\s?\d{2}\b")
RE_VALOR = re.compile(r"(\d{1,3}(?:\.\d{3})*,\d{2})\b")
# "Número:" às vezes sai como "Nungro:" no OCR; aceita qualquer palavra começando com N seguida de ":"
RE_NF = re.compile(r"\bN\w{3,6}\s*:\s*0*(\d{4,9})\b")


def ocr(caminho: Path) -> str:
    # --psm 6: bloco de texto uniforme, costuma funcionar bem em cupons
    r = subprocess.run(
        ["tesseract", str(caminho), "stdout", "-l", "por", "--psm", "6"],
        capture_output=True, text=True, check=True,
    )
    return r.stdout


def normalizar_valor(s: str) -> str:
    return s.replace(".", "").replace(",", ".")


def achar_valor(linhas: list[str]) -> str | None:
    """
    O total costuma aparecer em mais de uma linha (VALOR TOTAL, forma de pagamento, VALOR).
    O OCR erra dígitos (ex.: 9 vira 3), então escolhe o valor que mais se repete.
    Empate: fica com o maior.
    """
    from collections import Counter

    candidatos = []
    for ln in linhas:
        if re.search(r"valor|total|tef|debito|credito|pix|cart", ln, re.IGNORECASE):
            candidatos += [normalizar_valor(v) for v in RE_VALOR.findall(ln)]
    if not candidatos:
        return None
    contagem = Counter(candidatos)
    maior_freq = max(contagem.values())
    empatados = [v for v, n in contagem.items() if n == maior_freq]
    return max(empatados, key=float)


def achar_forma(texto: str) -> tuple[str | None, str]:
    """Devolve (forma, observação). Quando há sinais conflitantes, sinaliza."""
    t = texto.lower()
    formas = []
    if re.search(r"\bpix\b", t):
        formas.append("PIX")
    if re.search(r"d[ée]bito", t):
        formas.append("DEBITO")
    if re.search(r"cr[ée]dito", t):
        formas.append("CREDITO")
    if re.search(r"dinheiro", t):
        formas.append("DINHEIRO")
    voucher = re.search(r"voucher|alelo|sodexo|ticket|vr\s", t)

    if voucher:
        return "OUTRA", "pago com vale/voucher (ex.: alimentação); confira se a forma é esta"
    if len(formas) == 1:
        return formas[0], ""
    if len(formas) > 1:
        return None, f"formas conflitantes no texto: {', '.join(formas)}"
    return None, "forma de pagamento não identificada"


def achar_tipo(texto: str) -> str:
    t = texto.lower()
    if "nota fiscal" in t or "nfc-e" in t or "nfce" in t:
        return "nota_fiscal"
    if "venda" in t or "cupom" in t or "cart" in t:
        return "ticket"
    return "outro"


def achar_fornecedor(linhas: list[str]) -> str | None:
    for ln in linhas[:6]:
        limpa = re.sub(r"[^A-Za-zÀ-ú .\-]", "", ln).strip()
        if len(limpa) >= 8 and re.search(r"[A-Za-zÀ-ú]{4,}", limpa):
            return limpa
    return None


def processar(caminho: Path) -> dict:
    texto = ocr(caminho)
    linhas = [ln.strip() for ln in texto.splitlines() if ln.strip()]

    data = None
    m = RE_DATA.search(texto)
    if m:
        data = m.group(1)

    cnpj = None
    m = RE_CNPJ.search(texto)
    if m:
        cnpj = re.sub(r"\s", "", m.group(0))

    nf = None
    m = RE_NF.search(texto)
    if m:
        nf = m.group(1)

    valor = achar_valor(linhas)
    forma, obs_forma = achar_forma(texto)

    observacoes = []
    if obs_forma:
        observacoes.append(obs_forma)
    for nome, valor_campo in [("data", data), ("valor", valor), ("forma", forma)]:
        if not valor_campo:
            observacoes.append(f"{nome} não encontrado")

    return {
        "arquivo": caminho.name,
        "tipo": achar_tipo(texto),
        "data": data,
        "valor": valor,
        "forma_pagamento": forma,
        "fornecedor": achar_fornecedor(linhas),
        "cnpj": cnpj,
        "numero_nf": nf,
        "observacao": "; ".join(observacoes),
    }


def main() -> None:
    pasta = Path(sys.argv[1] if len(sys.argv) > 1 else "entrada")
    saida = Path(sys.argv[2] if len(sys.argv) > 2 else "saida/lancamentos_local.csv")

    imagens = sorted(p for p in pasta.iterdir() if p.suffix.lower() in EXTENSOES)
    if not imagens:
        sys.exit(f"Nenhuma imagem encontrada em {pasta}/")

    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        escritor.writeheader()
        for i, img in enumerate(imagens, 1):
            print(f"[{i}/{len(imagens)}] {img.name} ...", end=" ", flush=True)
            try:
                registro = processar(img)
                print("ok")
            except Exception as e:
                registro = {"arquivo": img.name, "observacao": f"ERRO: {e}"}
                print("ERRO")
            escritor.writerow({k: registro.get(k) for k in CAMPOS})

    print(f"\nPlanilha gerada: {saida}")


if __name__ == "__main__":
    main()
