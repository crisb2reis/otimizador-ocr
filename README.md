# Otimizador OCR

Lê fotos de tickets de pagamento e notas fiscais (NFC-e) e gera uma planilha CSV para conferência e lançamento no sistema financeiro.

O processamento roda **localmente**, com o Tesseract (OCR gratuito). Nenhuma imagem é enviada para a internet.

---

## Como funciona

1. Você coloca as fotos na pasta `entrada/`.
2. Roda o script `extrair_local.py`.
3. O script gera `saida/lancamentos_local.csv` com: arquivo, tipo, data, valor, forma de pagamento, fornecedor, CNPJ, número da NF e observação.
4. Você confere cada linha com a foto e lança no sistema.

> O OCR erra às vezes. Sempre confira o CSV antes de lançar. Campos com dúvida vêm preenchidos na coluna `observacao`.

---

## Pré-requisitos

- **Python 3.10 ou superior**
- **Tesseract OCR** com o idioma português (`por`)

---

## Instalação no Windows

### 1. Instalar o Python
1. Baixe em <https://www.python.org/downloads/>.
2. Na primeira tela do instalador, marque **"Add python.exe to PATH"**.
3. Clique em **Install Now**.

### 2. Instalar o Tesseract
1. Baixe o instalador em <https://github.com/UB-Mannheim/tesseract/wiki> (arquivo `tesseract-ocr-w64-setup-...exe`).
2. Durante a instalação, em **Additional language data**, marque **Portuguese**.
3. Conclua a instalação. O padrão é `C:\Program Files\Tesseract-OCR`.
4. Adicione o Tesseract ao PATH:
   - Pressione `Win + R`, digite `sysdm.cpl` e tecle Enter.
   - Aba **Avançado** → **Variáveis de Ambiente**.
   - Em **Variáveis do usuário**, selecione `Path` → **Editar** → **Novo** → cole `C:\Program Files\Tesseract-OCR` → **OK** em todas as janelas.
5. Abra um **novo** Prompt de Comando e confira:
   ```
   tesseract --version
   ```
   Deve aparecer a versão. Se aparecer "não é reconhecido", o PATH não foi salvo: feche e abra o terminal de novo.

### 3. Baixar o projeto
Pelo GitHub, clique em **Code → Download ZIP** e extraia em uma pasta, por exemplo `C:\otimizador-ocr`.
Ou, se tiver Git: `git clone https://github.com/crisb2reis/otimizador-ocr.git`

### 4. Criar a pasta de entrada
Dentro da pasta do projeto, crie a pasta `entrada` (se ela não existir).

### 5. Rodar
Abra o Prompt de Comando dentro da pasta do projeto (clique na barra de endereço do Explorador, digite `cmd` e Enter) e rode:
```
py extrair_local.py
```
Se o comando `py` não funcionar, use `python extrair_local.py`.

Resultado: `saida\lancamentos_local.csv`. Abra no Excel com **Dados → De Texto/CSV**, separador `;`.

---

## Instalação no macOS

### 1. Instalar o Homebrew (se ainda não tiver)
No Terminal:
```
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 2. Instalar o Python e o Tesseract com português
```
brew install python tesseract tesseract-lang
```
O pacote `tesseract-lang` traz o idioma português.

Confira:
```
tesseract --version
tesseract --list-langs | grep por
```

### 3. Baixar o projeto
```
git clone https://github.com/crisb2reis/otimizador-ocr.git
cd otimizador-ocr
```
Ou baixe o ZIP pelo GitHub (**Code → Download ZIP**) e extraia.

### 4. Criar a pasta de entrada
```
mkdir -p entrada
```

### 5. Rodar
```
python3 extrair_local.py
```

Resultado: `saida/lancamentos_local.csv`. Abra no Numbers ou Excel, com separador `;`.

---

## Como usar no dia a dia

1. Baixe as fotos do WhatsApp e coloque todas na pasta `entrada/`.
2. Rode o script (comandos acima).
3. Abra `saida/lancamentos_local.csv`.
4. Para cada linha, confira com a foto. Atenção especial às linhas com `observacao` preenchida.
5. Lance no sistema.

Para processar um lote novo, apague as fotos antigas de `entrada/` ou mova-as para outra pasta. O script processa tudo o que estiver na pasta.

Para mudar a pasta ou o nome do arquivo de saída:
```
python3 extrair_local.py minha_pasta resultado.csv
```

---

## Solução de problemas

| Problema | Causa provável | O que fazer |
|---|---|---|
| `tesseract` não reconhecido | PATH não configurado | Reinstale ou refaça o passo do PATH e abra um terminal novo |
| Erro de idioma `por` | Pacote português não instalado | Reinstale o Tesseract marcando Portuguese (Windows) ou instale `tesseract-lang` (Mac) |
| `Nenhuma imagem encontrada` | Pasta `entrada` vazia ou fotos em outro lugar | Coloque as fotos em `entrada/` |
| Campos vazios ou valor errado | Foto tremida, escura ou cortada | Tire outra foto, mais reta e com boa luz, ou lance manualmente |
| Forma de pagamento `OUTRA` | Pagamento com voucher/vale | Confira a foto e escolha a forma correta |

---

## Arquivos do projeto

- `extrair_local.py`: versão **gratuita e local** (usar esta).
- `extrair.py`: versão que usa a API da Anthropic (paga). Não é necessária para o uso normal.
- `requirements.txt`: dependência só da versão paga.
- `entrada/`: fotos a processar (não vão para o GitHub).
- `saida/`: planilhas geradas (não vão para o GitHub).

> **Privacidade:** as fotos e as planilhas contêm CNPJ, valores e dados de pagamento. O `.gitignore` impede que sejam enviadas ao GitHub. Não as compartilhe fora da empresa.
