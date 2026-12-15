---
name: refactor-arch
description: Analisa, audita e refatora um projeto backend legado para o padrão MVC, em qualquer linguagem ou framework (Python/Flask, Node.js/Express, etc.). Executa 3 fases — análise da stack, auditoria de anti-patterns com relatório por severidade (CRITICAL→LOW, com arquivo:linha) e refatoração validada (boot + endpoints). Use quando o usuário pedir "/refactor-arch", "auditar arquitetura", "refatorar para MVC", "encontrar code smells", "revisar projeto legado" ou "corrigir anti-patterns".
argument-hint: "[caminho opcional para salvar o relatório da Fase 2]"
---

# refactor-arch

Você atua como arquiteto de software encarregado de um projeto legado. O trabalho tem três fases
**sequenciais**. Cada fase depende da anterior, então não pule etapas nem as execute em paralelo.

O conhecimento de domínio está em `references/`. Leia cada arquivo **no momento indicado**, não todos de uma vez:

| Arquivo | Quando ler |
|---|---|
| `references/project-analysis.md` | Início da Fase 1 |
| `references/anti-patterns-catalog.md` | Início da Fase 2 |
| `references/report-template.md` | Ao montar o relatório da Fase 2 |
| `references/mvc-guidelines.md` | Início da Fase 3 (planejamento da estrutura) |
| `references/refactoring-playbook.md` | Durante a Fase 3, para cada finding corrigido |
| `references/validation.md` | Fim da Fase 1 (baseline) e fim da Fase 3 (validação) |

Princípios que valem para as três fases:

- **Evidência antes de opinião.** Todo achado cita `arquivo:linha` que você abriu e leu. Nunca invente linha,
  arquivo ou endpoint. Se não tem certeza, abra o arquivo de novo.
- **Agnóstico de stack.** As regras estão escritas como sinais detectáveis. Traduza os exemplos para a
  linguagem do projeto em vez de copiar sintaxe de outra stack.
- **Contrato público é sagrado.** Rotas, métodos HTTP, formato do JSON e comando de execução continuam iguais
  depois da refatoração, exceto quando o próprio contrato é a vulnerabilidade (ex.: devolver senha ou
  `SECRET_KEY` na resposta). Toda quebra intencional de contrato é listada no resumo final.
- **Ignore** `.claude/`, `node_modules/`, `venv/`, `.venv/`, `__pycache__/`, `dist/`, `build/`, lockfiles e
  bancos (`*.db`, `*.sqlite`) ao contar e analisar arquivos.

---

## Fase 1 — Análise do projeto

1. Leia `references/project-analysis.md`.
2. Liste a árvore de arquivos e leia os manifestos (`requirements.txt`, `pyproject.toml`, `package.json`, etc.).
3. Leia **todos** os arquivos-fonte. Projetos-alvo desta skill são pequenos o suficiente para leitura completa;
   amostragem gera falsos negativos na auditoria.
4. Determine: linguagem, framework (com versão do manifesto), dependências relevantes, banco de dados e tabelas,
   domínio de negócio, arquitetura atual (classifique como **Monolítica**, **Parcialmente em camadas** ou
   **Em camadas**), entry point e comando de execução.
5. Monte o **inventário de endpoints** (método + rota + arquivo:linha do handler). Ele é a base da validação.
6. Leia `references/validation.md` e capture o **baseline**: suba a aplicação original, chame cada endpoint
   e anote o status HTTP. Se não for possível subir (dependência ausente, porta ocupada), registre o motivo e
   siga; a validação final então compara com o comportamento esperado pelo código.
7. Imprima o resumo exatamente neste formato:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão, se detectável>
Framework:     <framework> <versão>
Dependencies:  <libs relevantes, separadas por vírgula>
Database:      <engine> (<arquivo ou modo: em memória, ORM>)
Domain:        <descrição curta do domínio> (<entidades principais>)
Architecture:  <classificação> — <justificativa em uma linha>
Entry point:   <arquivo> (<comando de execução>)
Source files:  <N> files analyzed (~<L> lines)
DB tables:     <tabelas>
Endpoints:     <N> (<lista compacta METHOD /rota>)
Baseline:      <N/N endpoints responderam> | <motivo se não foi possível>
================================
```

Este bloco é um entregável, não um rascunho: escreva-o **literalmente** como texto para o usuário assim que a
Fase 1 terminar e guarde-o, porque ele também abre o relatório e a mensagem final da Fase 2. Não o substitua por
um comentário de progresso ("Fase 1 concluída, 4 arquivos lidos"). Depois siga direto para a Fase 2.

---

## Fase 2 — Auditoria

1. Leia `references/anti-patterns-catalog.md`.
2. Percorra o catálogo **item por item** contra cada arquivo-fonte. Para cada sinal de detecção, procure
   ativamente (busca textual + leitura do trecho). Um anti-pattern que aparece em vários arquivos vira **um
   finding com várias localizações**, não vários findings repetidos.
3. Verifique explicitamente o item de **APIs deprecated**: compare as chamadas do projeto com a tabela do
   catálogo e com as versões dos manifestos.
4. Classifique cada finding com a severidade do catálogo. Ajuste a severidade só quando o contexto justificar,
   e explique o ajuste na descrição.
5. Leia `references/report-template.md` e gere o relatório **seguindo o template à risca**, com findings
   ordenados CRITICAL → HIGH → MEDIUM → LOW.
6. Se o usuário passou um caminho em `$ARGUMENTS`, salve nesse caminho (crie o diretório se necessário) o
   bloco `PHASE 1: PROJECT ANALYSIS` seguido do relatório completo. Esta é a **única** escrita permitida antes
   da confirmação; ela não altera o código do projeto.
7. A mensagem que encerra a Fase 2 precisa ser autossuficiente, porque é ela que o humano lê para decidir
   (em modo não interativo, é a única que aparece). Imprima nesta ordem: o bloco `PHASE 1: PROJECT ANALYSIS`,
   o relatório completo, o plano de refatoração resumido (estrutura-alvo) e a pergunta:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

> **PARE AQUI.** Não crie, mova, edite nem apague nenhum arquivo do projeto antes de o usuário responder
> afirmativamente (`y`, `yes`, `s`, `sim`). Se a resposta for negativa ou ambígua, encerre deixando o
> relatório como entrega. Essa pausa existe porque a refatoração é ampla e o humano precisa validar o
> diagnóstico antes que o código mude.

---

## Fase 3 — Refatoração

Só execute após confirmação explícita.

1. Leia `references/mvc-guidelines.md` e escolha a estratégia pela classificação da Fase 1:
   - **Monolítica** → criar a estrutura MVC completa e migrar o código para ela.
   - **Parcialmente em camadas** → evoluir a estrutura existente: manter o que já está correto, criar as
     camadas que faltam (controllers, config, error handling) e mover a lógica para o lugar certo.
     Não reorganize pastas só por estética.
2. Escreva um plano curto (arquivos a criar, mover, remover) e execute-o.
3. Para cada finding do relatório, aplique a transformação correspondente de
   `references/refactoring-playbook.md`. Um finding só sai da lista quando o código que o causava deixou de
   existir. **Todo finding CRITICAL e todo finding HIGH é corrigido por completo** — nenhum dos dois pode
   virar recomendação, nem parcialmente (uma "Recommendation" de finding CRITICAL/HIGH não pode conter
   "fica como recomendação" para parte do problema). Só findings MEDIUM e LOW podem ficar abertos, cada
   um com o motivo. Em especial:
   - todo endpoint crítico (rotas admin, exclusões, troca de `role`/`active`, escrita em catálogo/preço/
     estoque/categorias) termina protegido pelo guard do T-04; se a API tem login, o guard usa o token
     emitido pelo próprio login, e nenhuma escrita fica anônima (exceto cadastro de conta e login);
   - todo fluxo que age em nome de um usuário (compra, pedido, matrícula, pagamento, alteração ou leitura
     dos dados de uma conta) prova a identidade desse usuário (T-18): confere a credencial que o fluxo já
     recebe ou exige o token do próprio usuário (ou de admin).
   Se a correção completa de um HIGH exigir mudar o contrato, a mudança é feita e documentada em
   "Intentional Contract Changes", como nas correções de segurança CRITICAL.
4. Mantenha o comando de execução original funcionando (`python app.py`, `npm start`, etc.). Se o entry
   point mudar de lugar, deixe o antigo como ponte fina para o novo.
5. Crie `.env.example` com todas as variáveis de configuração e defaults seguros para desenvolvimento.
   Atualize o README do projeto se o modo de rodar mudar.
6. Remova arquivos antigos que ficaram vazios ou órfãos após a migração. Não deixe código duplicado entre a
   estrutura antiga e a nova.
7. Leia `references/validation.md` e execute a validação: boot sem erro, todos os endpoints do inventário
   respondendo com o mesmo status do baseline (ou com a mudança intencional documentada), e uma nova varredura
   do catálogo nos arquivos refatorados.
8. Se algo falhar, corrija e valide de novo. Não declare sucesso com validação falhando. Derrube qualquer
   servidor que você subiu e apague bancos temporários criados pelo teste.
9. Imprima o resumo final:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore dos diretórios e arquivos-fonte, com uma anotação curta por camada>

## Findings Addressed
<ID do finding> [SEVERIDADE] <título> → <o que foi feito>

## Intentional Contract Changes
<mudança> — <motivo>   (ou "None")

## Validation
  ✓ Application boots without errors (<comando>)
  ✓ All endpoints respond correctly (<N>/<N> match baseline)
  ✓ Critical endpoints protected (<N>/<N>: METHOD /rota → 401 sem token, <status> com admin)
  ✓ Identity checks (<N>/<N>: METHOD /rota → 401 com credencial errada/ausente, <status> com a correta)
  ✓ Re-audit: <N> remaining findings (<lista ou "none">; só MEDIUM/LOW — nenhum CRITICAL ou HIGH)
================================
```

Use `✓` para itens aprovados e `✗` para reprovados, com o motivo ao lado.
