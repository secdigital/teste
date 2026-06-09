"""
=============================================================
  Consulta CND/CRF - Caixa Economica Federal
  Baixa automaticamente o Certificado de Regularidade do FGTS
=============================================================

Requisitos:
    pip3 install requests beautifulsoup4

Uso:
    python3 consulta_cnd_caixa.py
    python3 consulta_cnd_caixa.py --cnpj 56285503000105 --uf CE
"""

import argparse
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Dependencias nao instaladas. Execute:")
    print("   pip3 install requests beautifulsoup4")
    sys.exit(1)

BASE_URL = "https://consulta-crf.caixa.gov.br/consultacrf"
FORM_URL = BASE_URL + "/pages/consultaEmpregador.jsf"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Connection": "keep-alive",
}


def limpar_cnpj(cnpj):
    return re.sub(r"[^\d]", "", cnpj)


def nome_arquivo(cnpj):
    data = datetime.now().strftime("%Y%m%d_%H%M%S")
    return "CRF_FGTS_" + cnpj + "_" + data + ".pdf"


def localizar_pdf(soup, base_url):
    for tag in soup.find_all(["a", "iframe", "embed", "frame"]):
        src = tag.get("href") or tag.get("src") or ""
        if "pdf" in src.lower() or "certidao" in src.lower() or "imprimir" in src.lower():
            if src.startswith("http"):
                return src
            return "https://consulta-crf.caixa.gov.br" + (src if src.startswith("/") else "/" + src)
    return None


def exibir_detalhes(soup):
    for tag in soup.find_all(["p", "span", "div", "td"]):
        texto = tag.get_text(strip=True)
        if len(texto) > 20 and any(k in texto.upper() for k in
           ["IRREGULAR", "DEBITO", "BLOQUEIO", "EMPRESA", "CNPJ", "SITUACAO"]):
            print("   -> " + texto[:120])


def salvar_html_debug(html):
    arq = "debug_resposta_caixa.html"
    Path(arq).write_text(html, encoding="utf-8", errors="replace")
    print("   HTML da resposta salvo em: " + arq)
    print("   Abra no navegador para ver o que o portal retornou.")


def consultar_crf(cnpj, uf="", tipo="CNPJ"):
    cnpj = limpar_cnpj(cnpj)

    print("")
    print("=" * 55)
    print("  Consulta CND/CRF - Caixa Economica Federal")
    print("=" * 55)
    print("  " + tipo + ": " + cnpj + "   UF: " + (uf or "(todas)"))
    print("=" * 55)
    print("")

    session = requests.Session()
    session.headers.update(HEADERS)

    print("Acessando o portal da Caixa...")
    try:
        resp = session.get(FORM_URL, timeout=30)
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("Erro ao acessar o portal: " + str(e))
        sys.exit(1)

    soup = BeautifulSoup(resp.text, "html.parser")

    vs_input = soup.find("input", {"name": "javax.faces.ViewState"})
    if not vs_input:
        print("Nao foi possivel capturar o ViewState do formulario.")
        print("Tente novamente. Se persistir, o site pode ter mudado.")
        sys.exit(1)

    view_state = vs_input["value"]
    form = soup.find("form")
    form_id = form.get("id", "form") if form else "form"

    print("Sessao iniciada. Enviando consulta...")
    time.sleep(1)

    payload = {
        form_id: form_id,
        form_id + ":tipoInscricao": tipo,
        form_id + ":inscricao": cnpj,
        form_id + ":uf": uf.upper() if uf else "",
        form_id + ":btnConsultar": "Consultar",
        "javax.faces.ViewState": view_state,
    }

    session.headers.update({
        "Referer": FORM_URL,
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": "https://consulta-crf.caixa.gov.br",
    })

    try:
        resp2 = session.post(FORM_URL, data=payload, timeout=30)
        resp2.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("Erro ao enviar consulta: " + str(e))
        sys.exit(1)

    soup2 = BeautifulSoup(resp2.text, "html.parser")
    texto_pagina = soup2.get_text(separator=" ", strip=True)

    if any(p in texto_pagina.upper() for p in ["IRREGULAR", "BLOQUEADO", "IMPEDIDO"]):
        print("RESULTADO: Empresa com IRREGULARIDADE no FGTS.")
        print("Nao e possivel emitir o CRF agora.")
        print("Acesse o portal para verificar os debitos:")
        print(FORM_URL)
        exibir_detalhes(soup2)
        sys.exit(0)

    if "NAO ENCONTRADO" in texto_pagina.upper() or "NÃO ENCONTRADO" in texto_pagina.upper():
        print("CNPJ/CPF nao encontrado na base do FGTS.")
        print("Verifique se o numero esta correto.")
        sys.exit(1)

    pdf_url = localizar_pdf(soup2, resp2.url)
    if not pdf_url:
        pdf_url = BASE_URL + "/pages/imprimirCertidao.jsf"

    print("Baixando o certificado PDF...")
    try:
        resp_pdf = session.get(pdf_url, timeout=30)
        resp_pdf.raise_for_status()
        content_type = resp_pdf.headers.get("Content-Type", "")

        if "pdf" in content_type or resp_pdf.content[:4] == b"%PDF":
            arquivo = nome_arquivo(cnpj)
            Path(arquivo).write_bytes(resp_pdf.content)
            tamanho = len(resp_pdf.content) // 1024
            print("")
            print("CRF baixado com sucesso!")
            print("Arquivo: " + arquivo + "  (" + str(tamanho) + " KB)")
            print("Local:   " + str(Path(arquivo).resolve()))
        else:
            soup3 = BeautifulSoup(resp_pdf.text, "html.parser")
            pdf_url2 = localizar_pdf(soup3, pdf_url)
            if pdf_url2 and pdf_url2 != pdf_url:
                resp_pdf2 = session.get(pdf_url2, timeout=30)
                if resp_pdf2.content[:4] == b"%PDF":
                    arquivo = nome_arquivo(cnpj)
                    Path(arquivo).write_bytes(resp_pdf2.content)
                    print("CRF baixado com sucesso!")
                    print("Arquivo: " + arquivo)
                    print("Local:   " + str(Path(arquivo).resolve()))
                    return
            print("")
            print("O portal retornou uma pagina HTML em vez do PDF.")
            print("Acesse diretamente: " + FORM_URL)
            salvar_html_debug(resp_pdf.text)

    except requests.exceptions.RequestException as e:
        print("Erro ao baixar o PDF: " + str(e))
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Consulta e baixa o CRF/CND do FGTS na Caixa Economica Federal"
    )
    parser.add_argument("--cnpj", default="56285503000105", help="CNPJ ou CPF da empresa")
    parser.add_argument("--uf", default="CE", help="UF do estabelecimento (ex: CE, SP)")
    parser.add_argument("--tipo", default="CNPJ", choices=["CNPJ", "CPF"], help="Tipo de inscricao")
    args = parser.parse_args()

    consultar_crf(cnpj=args.cnpj, uf=args.uf, tipo=args.tipo)
