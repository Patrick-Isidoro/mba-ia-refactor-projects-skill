# Template do Relatório de Auditoria — Fase 2

O relatório é o contrato entre a auditoria e a refatoração: o humano decide com base nele, e a Fase 3 usa
os IDs dos findings para rastrear o que foi corrigido. Siga o formato abaixo **sem trocar títulos nem a
ordem das seções**.

## Regras

1. **Ordenação:** CRITICAL → HIGH → MEDIUM → LOW. Dentro da mesma severidade, o de maior impacto primeiro.
2. **IDs:** `F-01`, `F-02`, ... na ordem em que aparecem no relatório.
3. **Localização exata:** `File:` sempre no formato `caminho/relativo:linha` ou `caminho:inicio-fim`.
   Para várias ocorrências, uma por linha em `Locations:`. Sem "vários arquivos", sem "aprox.".
4. **Catálogo:** cada finding referencia o ID do catálogo (`AP-xx`). Finding sem correspondência no
   catálogo usa `AP-NEW` e explica o sinal detectado.
5. **Evidência:** inclua o trecho de código culpado (1 a 3 linhas) em `Evidence:`.
6. **Contagem:** o `Summary` e o `Total` batem com o número de findings listados.
6b. **Recomendação de CRITICAL/HIGH é um plano de correção completo**, nunca "parte fica como
   recomendação" — a Fase 3 corrige tudo o que estiver em findings CRITICAL e HIGH.
7. **Idioma:** títulos de seção em inglês (como abaixo); descrição, impacto e recomendação em português.
8. **Deprecated:** a seção `Deprecated APIs` é obrigatória, mesmo que seja para dizer "Nenhuma encontrada".
9. **Cabeçalho da Fase 1:** o arquivo salvo e a mensagem final da Fase 2 começam pelo bloco
   `PHASE 1: PROJECT ANALYSIS` (formato definido no SKILL.md), imediatamente antes de `ARCHITECTURE AUDIT REPORT`.

## Formato

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta do projeto>
Stack:   <Linguagem> + <Framework> <versão>
Files:   <N> analyzed | ~<L> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | <título curto> | `<arquivo:linha>` |
| ... | ... | ... | ... |

## Findings

### F-01 [CRITICAL] <Título do anti-pattern>
Catalog: AP-xx
File: <arquivo:linha ou arquivo:inicio-fim>
Locations:
- <arquivo:linha> — <o que acontece ali>
- <arquivo:linha> — <...>
Evidence:
```<linguagem>
<trecho de 1 a 3 linhas>
```
Description: <o que está errado, em termos concretos deste projeto>
Impact: <consequência real: segurança, manutenção, performance, dados>
Recommendation: <transformação a aplicar, citando o playbook T-xx>

### F-02 [HIGH] ...

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| `<chamada>` | `<arquivo:linha>` | `<substituto>` | F-xx |

## Refactoring Plan
Target architecture: <MVC completo | evolução da estrutura existente>
<árvore-alvo resumida, uma linha por arquivo/pasta, com a camada>

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
````

## Exemplo de finding bem escrito

````markdown
### F-02 [CRITICAL] SQL Injection
Catalog: AP-02
File: models.py:28
Locations:
- models.py:28 — `get_produto_por_id` concatena `id`
- models.py:110 — `login_usuario` concatena email e senha (permite login sem senha)
Evidence:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
Description: 14 queries montadas por concatenação de strings com valores vindos da requisição.
Impact: `' OR '1'='1' --` no campo email autentica como o primeiro usuário (admin).
Recommendation: queries parametrizadas com placeholders (playbook T-02).
````

## Exemplo de finding ruim (não faça)

```markdown
### [HIGH] Código ruim
File: vários arquivos
Description: O código tem problemas de qualidade.
```

Falta localização exata, catálogo, evidência, impacto e recomendação acionável.
