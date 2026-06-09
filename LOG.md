# Log — Consulta CND/CRF Caixa Econômica Federal

**Data:** 09/06/2026  
**Objetivo:** Automatizar a consulta e download da Certidão Negativa de Débitos (CND) / Certificado de Regularidade do FGTS (CRF) no portal da Caixa Econômica Federal.

---

## 1. O que foi tentado

### Etapa 1 — Skill de orientação
Criada uma `SKILL.md` que orienta o usuário sobre o processo de consulta da CND/CRF:
- URL do portal oficial
- Dados necessários (CNPJ, UF)
- Como interpretar o resultado
- O que fazer em caso de irregularidade

**Resultado:** ✅ Skill criada com sucesso. Limitação: apenas orientação, sem automação.

---

### Etapa 2 — Tentativa de acesso direto pelo Claude
Tentativa de acessar `https://consulta-crf.caixa.gov.br` diretamente pelo ambiente do Claude.

**Resultado:** ❌ Bloqueado — domínio `*.caixa.gov.br` não permitido na rede do ambiente Anthropic.  
**Erro:** `HTTP 403 — x-deny-reason: host_not_allowed`

---

### Etapa 3 — Script Python para rodar localmente
Criado script `consulta_cnd_caixa.py` para o usuário rodar na própria máquina:
- Abre sessão HTTP no portal da Caixa
- Captura `ViewState` do formulário JSF
- Submete CNPJ `56285503000105` e UF `CE`
- Tenta localizar e baixar o PDF do CRF

**Ambiente do usuário:** macOS, Python 3.9  
**Problema encontrado:** Erro de sintaxe — `str | None` não suportado no Python 3.9 (requer 3.10+)  
**Correção:** Substituído por `Optional[str]` via `typing`

**Resultado após correção:** ✅ Script conectou e submeteu o formulário com sucesso.

---

### Etapa 4 — Bloqueio por captcha
O portal retornou uma página com **hCaptcha** em vez do resultado da consulta.

```
"Toque no quadro abaixo para poder verificar que você não é robô."
hCaptcha sitekey: ae73173b-7003-44e0-bc87-654d0dab8b75
```

**Resultado:** ❌ Automação bloqueada por captcha humano. Não há solução técnica viável sem interação humana.

---

## 2. Conclusão

| Método | Resultado |
|--------|-----------|
| Acesso direto pelo Claude | ❌ Rede bloqueada |
| Script Python local | ⚠️ Bloqueado por captcha |
| Acesso manual no navegador | ✅ Funciona normalmente |

**A única forma viável de obter o CRF/CND é acessar manualmente pelo navegador:**  
🔗 https://consulta-crf.caixa.gov.br/consultacrf/pages/consultaEmpregador.jsf

---

## 3. Motivos técnicos que impedem a automação

1. **Captcha (hCaptcha):** O portal detecta requisições automáticas e exige resolução humana.
2. **Domínio bloqueado:** `*.caixa.gov.br` não é acessível pela rede do Claude (Anthropic).
3. **Tecnologia JSF:** Formulários com sessão de servidor, cookies e ViewState — difíceis de automatizar.
4. **Sem API pública:** A Caixa não disponibiliza endpoint REST para consulta programática.

---

## 4. Arquivos gerados

| Arquivo | Descrição |
|---------|-----------|
| `consulta_cnd_caixa.py` | Script Python para consulta local |
| `cnd-caixa.skill` | Skill de orientação para o Claude |
| `LOG.md` | Este arquivo de log |

---

## 5. CNPJ consultado

| Campo | Valor |
|-------|-------|
| CNPJ | 56285503000105 |
| UF | CE |
| Tipo | CNPJ |
