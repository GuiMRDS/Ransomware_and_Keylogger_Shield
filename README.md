# 🛡️ Ransomware & Keylogger Shield

> ⚠️ **Aviso Legal:** Este projeto foi desenvolvido **exclusivamente para fins educacionais**, em ambiente controlado e isolado. Nenhum código aqui deve ser utilizado para atividades ilegais ou maliciosas. O objetivo é compreender como ataques funcionam para **melhorar a segurança de sistemas**.

Projeto de **Cibersegurança** que combina simulação ofensiva e defesa ativa contra dois dos ataques mais comuns no mundo digital: **Ransomware** e **Keylogger**.

---

## 🎯 Objetivo

Entender na prática como ransomwares e keyloggers operam — desde a execução do ataque até a detecção e resposta — desenvolvendo uma visão completa do ciclo de ataque e defesa em segurança da informação.

---

## 🗂️ Estrutura do Projeto

```
Ransomware_and_Keylogger_Shield/
├── Malwares/
│   ├── Keylogger/            # Simulações de keylogger (estudo)
│   └── Ransomware/           # Simulação de ransomware e descriptografia (estudo)
├── defense/
│   ├── detector.py           # Detector de processos suspeitos
│   └── shield.py             # Monitor de integridade com arquivos-isca
├── docs/
│   └── relatorio.md          # Relatório técnico
├── tests/
│   ├── test_detector.py      # Testes do detector
│   └── test_shield.py        # Testes do Shield com eventos simulados
└── README.md
```

---

## ⚔️ Módulos

### 🔴 Módulo de Ransomware

Simula o comportamento de um ransomware real:

- Varredura de diretório-alvo em busca de arquivos
- Criptografia dos arquivos utilizando algoritmo simétrico
- Geração de chave de descriptografia
- Simulação de nota de resgate

**Contramedida incluída:** script de descriptografia que restaura os arquivos utilizando a chave gerada, demonstrando como backups e chaves seguras são essenciais para a recuperação.

---

### ⌨️ Módulo de Keylogger

Simula a captura silenciosa de teclas digitadas:

- Monitoramento de eventos de teclado em segundo plano
- Registro das teclas capturadas em arquivo de log
- Simulação de exfiltração dos dados

**Contramedida incluída:** `defense/detector.py` lista os processos e analisa, sem executar, os scripts Python em uso. Um processo com indício de captura de teclado gera alerta médio, ou alto se também usar rede, rodar sem janela ou estiver em pasta temporária.

**Limitações:** o detector aponta indícios, não provas, e programas legítimos podem aparecer. Fora do Python, a cobertura é pequena: programas compilados e código ofuscado podem passar despercebidos. No Windows, scripts iniciados com caminho relativo não são analisados, mas são listados.

---

### 🛡️ Script de Defesa — Shield

Monitora uma pasta e alerta sobre sinais típicos de ransomware:

- **Integridade:** compara o SHA-256 dos arquivos com uma referência
- **Arquivos-isca:** alerta crítico se uma isca for alterada ou removida
- **Alteração em massa:** alerta crítico quando muitos arquivos mudam ou somem
- **Resposta:** recomendações básicas junto aos alertas críticos

**Limitações:** o Shield detecta, mas não bloqueia processos nem restaura arquivos. A verificação é periódica, então há um atraso até o alerta. O arquivo de estado não é protegido contra adulteração. Ele não substitui backup nem antivírus.

Resultados dos testes e análise completa no [relatório técnico](docs/relatorio.md).

---

## 🛠️ Tecnologias Utilizadas

| Tecnologia | Uso |
|---|---|
| Python | Desenvolvimento de todos os módulos |
| Linux | Ambiente de execução e testes |
| Kali Linux | Ambiente de análise de segurança |
| Git / GitHub | Versionamento de código |

---

## 🚀 Como Executar

O Shield e o detector requerem apenas Python 3.8 ou superior, sem dependências externas.

```bash
# 1. Criar as iscas e a referência de hashes
python defense/shield.py init CAMINHO_DA_PASTA

# 2. Verificar uma vez (código de saída: 0 = sem mudanças, 1 = alertas, 2 = erro)
python defense/shield.py check CAMINHO_DA_PASTA

# 3. Ou monitorar continuamente
python defense/shield.py monitor CAMINHO_DA_PASTA --interval 2 --threshold 10

# Procurar processos suspeitos (mesmos códigos de saída)
python defense/detector.py

# Executar os testes
python -m unittest discover -s tests -v
```

O `init` cria dois arquivos-isca na pasta escolhida. A referência fica em `~/.shield/`; use `init --force` para atualizá-la após mudanças legítimas.

> 🔒 **Recomendação:** o conteúdo de `Malwares/` é apenas para estudo, em máquina virtual isolada, nunca no sistema principal.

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
