# 🛡️ Ransomware & Keylogger Shield

[![Testes](https://github.com/GuiMRDS/Ransomware_and_Keylogger_Shield/actions/workflows/testes.yml/badge.svg?branch=main)](https://github.com/GuiMRDS/Ransomware_and_Keylogger_Shield/actions/workflows/testes.yml)

> ⚠️ **Aviso Legal:** Este projeto foi desenvolvido **exclusivamente para fins educacionais**, em ambiente controlado e isolado. Nenhum código aqui deve ser utilizado para atividades ilegais ou maliciosas. O objetivo é compreender como ataques funcionam para **melhorar a segurança de sistemas**.

Projeto de **cibersegurança** em Python que estuda como ransomwares e keyloggers funcionam e oferece duas ferramentas para detectá-los:

- 🛡️ **Shield:** monitora uma pasta e alerta sobre sinais de ransomware
- 🔍 **Detector:** procura processos com indícios de keylogger

As duas ferramentas apenas alertam. Elas não bloqueiam ataques nem substituem backup e antivírus.

**Documentação:** [Guia de uso](docs/guia-de-uso.md) · [Relatório técnico](docs/relatorio.md)

---

## 🚀 Começando

Você precisa do Python 3.8 ou superior (testado no 3.8 e no 3.14). Não há dependências para instalar.

```bash
git clone https://github.com/GuiMRDS/Ransomware_and_Keylogger_Shield.git
cd Ransomware_and_Keylogger_Shield
```

### Demonstração do Shield

Este exemplo é seguro: usa uma pasta de teste e não executa nenhum malware.

```bash
# 1. Criar uma pasta de teste com um arquivo
mkdir ../shield-demo
echo teste > ../shield-demo/documento.txt

# 2. Criar as iscas e a referência
python defense/shield.py init ../shield-demo

# 3. Simular um ataque alterando uma isca
echo alterado > ../shield-demo/zzz_shield_isca.txt

# 4. Verificar
python defense/shield.py check ../shield-demo
```

Resultado:

```
[2026-12-26 18:00:00] [CRITICO] Arquivo-isca alterado ou removido: zzz_shield_isca.txt
  Resposta sugerida: isole a máquina da rede, preserve as evidências
  e restaure os dados a partir de um backup verificado.
```

Para vigiar uma pasta continuamente, use `monitor` no lugar de `check`. Aqui, 12 documentos de teste e as 2 iscas foram alterados de uma vez:

![Saída do Shield: alertas críticos para as duas iscas e para a alteração em massa de 14 arquivos, seguidos de avisos por arquivo](docs/imagens/monitor.png)

### Procurar keyloggers

```bash
python defense/detector.py
```

Exemplo com um script inofensivo, que contém os indícios mas não captura nada:

![Saída do detector: alerta alto para um processo Python com captura de teclado, uso de rede e script em pasta temporária](docs/imagens/detector.png)

---

## 🛡️ Como a defesa funciona

| Ferramenta | Sinal procurado | Principal limitação |
|---|---|---|
| Shield | Iscas alteradas, muitos arquivos mudando de uma vez, hashes diferentes da referência | Verifica em intervalos, então há um atraso até o alerta |
| Detector | Código ou processo que captura o teclado, com agravantes como uso de rede | Programas compilados ou ofuscados podem passar despercebidos |

As ferramentas foram testadas com eventos simulados, não com malware real. O [relatório técnico](docs/relatorio.md) traz os resultados e todas as limitações.

---

## 🔴 Simulações de ataque

A pasta `Malwares/` contém os códigos usados no estudo:

- **Ransomware:** criptografa arquivos de teste com chave simétrica e inclui o script que os recupera
- **Keylogger:** registra teclas em arquivo local ou as envia por e-mail

> 🔒 Esse conteúdo é apenas para estudo, em máquina virtual isolada, nunca no sistema principal. As ferramentas de defesa não dependem dele.

---

## 🗂️ Estrutura do projeto

```
Ransomware_and_Keylogger_Shield/
├── defense/
│   ├── shield.py             # Monitor de integridade com arquivos-isca
│   └── detector.py           # Detector de processos suspeitos
├── docs/
│   ├── imagens/              # Exemplos de saída das ferramentas
│   ├── guia-de-uso.md        # Comandos, opções e problemas comuns
│   └── relatorio.md          # Métodos, resultados e limitações
├── tests/                    # Testes automatizados das defesas
├── Malwares/                 # Simulações para estudo
└── README.md
```

---

## 🧪 Testes

```bash
python -m unittest discover -s tests -v
```

São 31 testes, aprovados no Windows 11 e no Ubuntu (WSL). Um teste de cada sistema é ignorado no outro. Eles usam pastas temporárias e não executam nada de `Malwares/`.

O GitHub Actions os executa a cada push na `main` e em pull requests, no Windows e no Ubuntu, com Python 3.8 e 3.14.

| Área | O que é verificado |
|---|---|
| Shield | Mudanças em arquivos, iscas, limite de alteração em massa, acentos, referência ausente ou corrompida e o monitor em execução real |
| Detector | Níveis de alerta, ausência de falso positivo em comentários e textos, scripts ilegíveis e detecção de um processo real inofensivo |

---

## 📚 O que foi Aprendido

- Como ransomwares criptografam arquivos e sequestram dados
- Como keyloggers capturam informações sem interação do usuário
- Técnicas de detecção de comportamento malicioso
- Boas práticas de defesa: backups, monitoramento de processos e resposta a incidentes
- Fundamentos de **hacking ético** e análise de vulnerabilidades

---

## 👨‍💻 Autor

**Guilherme Marinho**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-guilherme--marinho04-blue?style=flat&logo=linkedin)](https://www.linkedin.com/in/guilherme-marinho04/)
[![GitHub](https://img.shields.io/badge/GitHub-GuiMRDS-black?style=flat&logo=github)](https://github.com/GuiMRDS)
[![Email](https://img.shields.io/badge/Email-guimars22%40gmail.com-red?style=flat&logo=gmail)](mailto:guimars22@gmail.com)

---

## 📄 Licença

Este projeto foi desenvolvido para fins educacionais. Uso malicioso é estritamente proibido e de responsabilidade exclusiva do usuário.
