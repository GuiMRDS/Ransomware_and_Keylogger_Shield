# Relatório técnico: defesas contra ransomware e keylogger

Dezembro de 2026

## Resumo

O projeto inclui duas ferramentas de defesa em Python, sem dependências externas:

- `defense/shield.py` detecta alterações em arquivos típicas de ransomware.
- `defense/detector.py` procura processos com indícios de captura de teclado.

Nos testes com eventos simulados, ambas detectaram os sinais para os quais foram feitas. As duas apenas alertam: não bloqueiam ataques nem recuperam dados.

O ransomware de estudo da pasta `Malwares/` foi executado ponta a ponta contra o Shield, numa pasta de teste isolada e descartável (ver *Demonstração ponta a ponta*). O keylogger foi avaliado apenas de forma estática, sem ser executado. Os resultados mostram que os sinais do próprio projeto são detectados, mas não medem a eficácia contra famílias de malware reais e desconhecidas.

## Shield: monitor de integridade

| Sinal | Como é detectado | Alerta |
|---|---|---|
| Isca alterada ou removida | Dois arquivos que ninguém deveria tocar | Crítico |
| Alteração em massa | 10 ou mais arquivos alterados ou removidos entre verificações (configurável) | Crítico |
| Mudança individual | SHA-256 diferente da referência, arquivo novo, removido ou ilegível | Aviso |

As iscas têm nomes que ficam no início e no fim da ordem alfabética, para serem atingidas cedo por uma varredura em qualquer dos dois sentidos.

O `check` compara a pasta com a referência criada pelo `init`. O `monitor` compara cada verificação com a anterior e, por isso, alerta uma vez por mudança.

## Detector de processos

O detector lista os processos e examina a árvore sintática dos scripts Python em uso, sem executá-los. Palavras em comentários e textos não contam como indício.

- **Médio:** biblioteca de captura, API de teclado do Windows ou leitura de `/dev/input`.
- **Alto:** um desses indícios em Python, somado a uso de rede, execução sem janela ou script em pasta temporária.

O uso de rede sozinho não gera alerta, para reduzir falsos positivos.

## Resultados

Testes automatizados: 31, aprovados no Windows 11 e no Ubuntu (WSL). Um teste de cada sistema é ignorado no outro. No Windows, também foram aprovados com o Python 3.8.

### Shield

Medições no Windows 11 com Python 3.14.5, em uma única máquina. Cada valor é a mediana de 5 repetições.

| Cenário | Resultado |
|---|---|
| Verificar 100 arquivos de 10 KB | 0,05 s |
| Verificar 1.000 arquivos de 10 KB | 0,48 s |
| Verificar 1.000 arquivos de 100 KB | 0,53 s |
| Alterar 100 arquivos e as 2 iscas, com intervalo de 2 s | 3 alertas críticos em 1,4 s |

O tempo até o alerta depende do momento do ataque dentro do intervalo. Neste teste, a alteração sempre começou cerca de 0,7 s após o início do monitoramento. No pior caso, o atraso se aproxima do intervalo somado ao tempo de verificação.

### Detector

| Cenário | Resultado |
|---|---|
| Windows em uso normal, 299 processos | Nenhum suspeito; 1 processo Python não analisado por completo |
| Ubuntu (WSL) em uso normal, 77 processos | Nenhum suspeito |
| Script inofensivo com indícios de captura e rede | Alerta alto nos dois sistemas |
| Terminal com nomes de APIs de teclado no comando | Alerta médio: falso positivo |

A leitura de `/dev/input` foi testada apenas com dados simulados.

## Demonstração ponta a ponta (ransomware × Shield)

O ransomware de estudo foi executado contra uma pasta vigiada pelo Shield, em uma pasta de teste descartável. Nenhum arquivo do repositório é alterado, e o keylogger **não** é executado (ele capturaria o teclado real da máquina).

```bash
# 1. Pasta-alvo descartável, com documentos de teste
mkdir -p demo/test_files
cp Malwares/Ransomware/test_files/*.txt demo/test_files/

# 2. Shield cria as iscas e a referência de hashes
python defense/shield.py init demo/test_files --state demo/estado.json

# 3. Executar o ransomware de estudo contra a pasta-alvo
cp Malwares/Ransomware/ransomware.py demo/
cd demo && python ransomware.py && cd ..

# 4. Shield detecta a alteração
python defense/shield.py check demo/test_files --state demo/estado.json
```

Saída do passo 4:

```
[CRITICO] Arquivo-isca alterado ou removido: !_000_shield_isca.txt
[CRITICO] Arquivo-isca alterado ou removido: zzz_shield_isca.txt
[AVISO] modificados: Dados_Confidenciais.txt
[AVISO] modificados: senhas.txt
  Resposta sugerida: isole a máquina da rede, preserve as evidências
  e restaure os dados a partir de um backup verificado.
```

O ransomware criptografa todos os arquivos da pasta, inclusive as duas iscas, que ninguém deveria tocar — por isso o Shield emite alerta crítico. A pasta-alvo pode ser restaurada com `descriptografar.py` ou simplesmente apagada (`rm -rf demo`). Com dez ou mais arquivos, o alerta de alteração em massa também dispara.

## Limitações

**Shield**

- Há um atraso entre a alteração e o alerta, e arquivos podem ser perdidos nesse período.
- Cada verificação relê todos os arquivos, o que é lento em pastas grandes.
- O arquivo de referência não é protegido contra adulteração.
- Mudanças legítimas em lote também geram alertas.

**Detector**

- Programas compilados e código ofuscado podem passar despercebidos.
- No Windows, scripts iniciados com caminho relativo não são analisados, mas são listados.
- No Linux, sem root, a visão dos processos de outros usuários é parcial.
- Um indício não prova má intenção: atalhos e ferramentas de acessibilidade também usam o teclado.

## Resposta a incidentes

1. Isole a máquina da rede.
2. Preserve as evidências: alertas, lista de processos e arquivos suspeitos.
3. Em caso de keylogger, troque as senhas **a partir de outro dispositivo** e revogue as sessões abertas.
4. Em caso de ransomware, restaure os dados de um backup verificado, em um sistema limpo.
5. Identifique a origem do ataque antes de reconectar a máquina.

## Prevenção

- Mantenha backups, com pelo menos uma cópia desconectada, e teste a restauração.
- Use autenticação em dois fatores, que reduz o dano de uma senha capturada.
- Mantenha o sistema atualizado e evite usar conta de administrador no dia a dia.
- Use um antivírus ou EDR. As ferramentas deste projeto são complementares e educacionais.

## Como reproduzir

```bash
python -m unittest discover -s tests -v
python defense/shield.py init CAMINHO_DA_PASTA
python defense/shield.py monitor CAMINHO_DA_PASTA
python defense/detector.py
```
