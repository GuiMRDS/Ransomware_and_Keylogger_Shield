# Guia de uso

Execute os comandos na raiz do repositório. Em alguns sistemas Linux, use `python3` no lugar de `python`.

## Shield

O Shield tem três comandos. Todos recebem a pasta a ser protegida.

| Comando | O que faz |
|---|---|
| `init PASTA` | Cria as iscas e guarda os hashes dos arquivos como referência |
| `check PASTA` | Compara a pasta com a referência uma vez |
| `monitor PASTA` | Verifica continuamente até você pressionar Ctrl+C |

| Opção | Comandos | Padrão | Função |
|---|---|---|---|
| `--state ARQUIVO` | todos | `~/.shield/` | Onde guardar ou ler a referência |
| `--force` | `init` | desligado | Substitui uma referência existente |
| `--threshold N` | `check`, `monitor` | 10 | Quantos arquivos alterados ou removidos geram o alerta em massa |
| `--interval S` | `monitor` | 2 | Segundos de espera entre verificações |

Se usar `--state` no `init`, repita a mesma opção nos outros comandos.

### Como ler os alertas

| Mensagem | Significado | O que fazer |
|---|---|---|
| `[CRITICO] Arquivo-isca alterado ou removido` | Algo mexeu em um arquivo que ninguém deveria tocar | Investigue imediatamente |
| `[CRITICO] Alteração em massa` | Muitos arquivos mudaram ou sumiram | Confirme se foi você; se não, isole a máquina |
| `[AVISO] criados`, `modificados`, `removidos` | Mudança em um arquivo | Confira se era esperada |
| `[AVISO] ilegiveis` | O arquivo não pôde ser lido | Verifique permissões ou se está em uso |

### Depois de mudanças legítimas

Confira as mudanças com o `check` e só então atualize a referência:

```bash
python defense/shield.py init PASTA --force
```

Atualizar sem conferir faz o Shield aceitar qualquer alteração indevida como normal.

### Parar de usar

Apague os arquivos `!_000_shield_isca.txt` e `zzz_shield_isca.txt` da pasta monitorada e a referência indicada pelo `init` na linha `Estado:`.

## Detector

```bash
python defense/detector.py
```

Ele faz uma única varredura e não tem opções.

| Nível | Significado |
|---|---|
| `MEDIO` | Há indício de captura de teclado |
| `ALTO` | Há captura e também uso de rede, execução sem janela ou script em pasta temporária |

Ao receber um alerta, confira a origem do programa antes de encerrá-lo. Atalhos de teclado e ferramentas de acessibilidade também podem aparecer.

A linha `Python não analisado por completo` lista processos cujo código não pôde ser examinado. Isso não indica que sejam maliciosos.

No Linux, execute com `sudo` para enxergar também os processos de outros usuários.

## Códigos de saída

Úteis para usar as ferramentas em scripts.

| Código | `check` e `detector.py` | `init` | `monitor` |
|---|---|---|---|
| 0 | Nada encontrado | Referência criada | Encerrado com Ctrl+C |
| 1 | Há alertas | - | - |
| 2 | Erro | Erro | Erro |

## Problemas comuns

| Mensagem | Solução |
|---|---|
| `Nenhuma referência encontrada` | Execute o `init` nessa pasta primeiro |
| `Já existe uma referência` | Use `check`, ou `init --force` para substituí-la |
| `já existe com outro conteúdo` | Uma isca foi alterada. Investigue; se for seguro, apague-a e repita o `init` |
| `Pasta inacessível` | Confira o caminho e as permissões |
| O monitor está lento | Escolha uma pasta menor ou aumente o `--interval` |
