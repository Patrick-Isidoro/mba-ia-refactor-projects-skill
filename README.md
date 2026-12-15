# Refatoração Arquitetural Automatizada com a Skill `refactor-arch`

Entrega do desafio **Criação de Skills — Refatoração Arquitetural Automatizada** (MBA, módulo Desenvolvimento de Software e Aplicações com IA). O enunciado original está no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill#readme).

A skill `refactor-arch` para o Claude Code analisa um projeto backend legado, audita contra um catálogo de anti-patterns, gera um relatório por severidade e, depois da confirmação humana, refatora para MVC e valida que a API continua respondendo. Ela foi executada nos três projetos do repositório: dois em Python/Flask e um em Node.js/Express.

| Entregável | Local |
|---|---|
| Skill (SKILL.md + 6 referências) | `<projeto>/.claude/skills/refactor-arch/`, idêntica nos 3 projetos |
| Código refatorado | `code-smells-project/`, `ecommerce-api-legacy/`, `task-manager-api/` |
| Relatórios de auditoria (saída da Fase 2) | `reports/audit-project-{1,2,3}.md` |
| Logs de validação pós-refatoração | `reports/validation-logs.md` |

---

## A) Análise Manual

Antes de escrever a skill, li o código dos três projetos e subi cada aplicação original para registrar o comportamento de base de todos os endpoints. Dois problemas foram confirmados em execução, não só na leitura: no projeto 1, `POST /login` com email `' OR '1'='1' --` autentica como admin, e criar um produto chamado `O'Reilly` derruba a API com `500 near "Reilly": syntax error`.

### Projeto 1 — `code-smells-project` (Python/Flask, API de e-commerce)

4 arquivos, ~780 linhas. Monolito: `models.py` concentra SQL, regra de negócio e formatação de 4 domínios, e `app.py` mistura bootstrap, rotas e endpoints administrativos.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection em praticamente todas as queries | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155-166, 174, 188, 192, 280, 289-297` | Queries montadas por concatenação. Confirmado: `' OR '1'='1' --` no login entra como admin, e qualquer apóstrofo quebra a escrita com 500. |
| 2 | CRITICAL | Endpoints administrativos sem autenticação, incluindo execução de SQL arbitrário | `app.py:47-57` (`/admin/reset-db`), `app.py:59-78` (`/admin/query`) | Qualquer cliente apaga o banco inteiro ou roda qualquer comando SQL. |
| 3 | CRITICAL | `SECRET_KEY` hardcoded e devolvida pelo `/health` | `app.py:7`, `controllers.py:285-289` | O segredo está no repositório e é publicado por um endpoint público, junto com `debug` e `db_path`. |
| 4 | CRITICAL | Senhas em texto puro, comparadas no SQL e devolvidas pela API | `database.py:75-79`, `models.py:83, 99, 109-111, 126-129` | `GET /usuarios` devolve a senha de todos os usuários. Um vazamento do banco expõe senhas reutilizáveis. |
| 5 | CRITICAL | God File `models.py` | `models.py:1-314` | Produtos, usuários, pedidos e relatórios num único arquivo, com SQL, regra de desconto e serialização juntos. Impossível testar ou mudar uma parte isolada. |
| 6 | HIGH | Criação de pedido sem transação | `models.py:133-169` | O estoque é checado numa query e decrementado em outra, sem `BEGIN/ROLLBACK`. Uma falha no meio deixa pedido sem itens ou estoque baixado sem pedido. |
| 7 | HIGH | Conexão global mutável compartilhada entre threads | `database.py:4-11` | `global db_connection` com `check_same_thread=False`: estado oculto, sujeito a corrida, e impede injetar outro banco em teste. |
| 8 | HIGH | `debug=True` e bind em `0.0.0.0` fixos | `app.py:8, 88` | O debugger do Werkzeug exposto na rede permite execução remota de código. |
| 9 | MEDIUM | Queries N+1 na listagem de pedidos | `models.py:171-233` | 1 + N + N×M queries por chamada (pedido → itens → nome do produto). Além disso, as duas funções são cópias uma da outra. |
| 10 | MEDIUM | Tratamento de erro que vaza detalhes internos | `controllers.py` (17 handlers, ex.: `:10-12`, `:60-62`) | `except Exception as e: return {"erro": str(e)}, 500` devolve a mensagem do SQLite ao cliente, e não há handler central. |
| 11 | MEDIUM | Validação inconsistente entre criar e atualizar | `controllers.py:24-62` vs `:64-96` | O update não valida tamanho do nome nem categoria. Preço como string estoura `TypeError` (500 em vez de 400). |
| 12 | LOW | `print` simulando notificações e logs | `controllers.py:8, 57, 179, 182, 208-210, 248-250`, `app.py:56, 83-86` | Sem nível nem destino configurável. As "notificações" de e-mail, SMS e push são prints dentro do controller. |
| 13 | LOW | Magic numbers e listas inline | `models.py:256-262` (faixas de desconto), `controllers.py:47-52, 242` | Regra de negócio escondida em literais (`10000`, `0.1`, lista de categorias e status). |
| 14 | LOW | Imports e código mortos | `models.py:2`, `database.py:2`, `controllers.py:268` | `import sqlite3`/`os` sem uso e `SELECT 1` cujo resultado é descartado. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

3 arquivos, ~180 linhas. Toda a aplicação vive na classe `AppManager`: cria o banco em memória, faz o seed, registra as rotas e processa o pagamento.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais de produção hardcoded | `src/utils.js:1-7` | Senha do banco, chave `pk_live_` do gateway de pagamento e usuário SMTP commitados. |
| 2 | CRITICAL | Número do cartão e chave do gateway em log | `src/AppManager.js:45` | `console.log` com o PAN completo e a chave de pagamento. Isso viola PCI-DSS e vaza segredo para qualquer agregador de log. |
| 3 | CRITICAL | "Hash" de senha reversível e senha default | `src/utils.js:17-23`, `src/AppManager.js:68` | `badCrypto` repete os 2 primeiros caracteres do base64 da senha: senhas com o mesmo início geram o mesmo "hash". Sem senha, o usuário é criado com `123456`. |
| 4 | CRITICAL | God Class `AppManager` | `src/AppManager.js:4-139` | Banco, schema, seed, rotas, regra de pagamento e auditoria numa só classe. |
| 5 | HIGH | Checkout sem transação, com regra de pagamento na rota | `src/AppManager.js:28-78` (aprovação em `:46`, escritas em `:50-61`) | Matrícula, pagamento e auditoria são gravados em callbacks independentes. Se o 2º falhar, a matrícula fica sem pagamento. |
| 6 | HIGH | Exclusão de usuário deixa dados órfãos, e rotas admin abertas | `src/AppManager.js:131-137`, `:80` | O próprio texto da resposta admite matrículas e pagamentos "sujos". O relatório financeiro é público. |
| 7 | HIGH | Estado global mutável exportado | `src/utils.js:9-15, 25` | `globalCache` e `totalRevenue` são módulos mutáveis compartilhados, e o cache cresce sem limite. |
| 8 | MEDIUM | Callback hell com N+1 no relatório financeiro | `src/AppManager.js:80-129` | Para cada curso, uma query de matrículas. Para cada matrícula, mais duas. A conclusão é controlada por contadores manuais e os `err` são ignorados (`:92, 104, 106`). |
| 9 | MEDIUM | Erros de callback ignorados | `src/AppManager.js:57, 133` | `DELETE /api/users/:id` responde 200 mesmo quando o usuário não existe ou o SQL falha. |
| 10 | MEDIUM | Validação mínima de entrada | `src/AppManager.js:35` | Só checa presença. Não valida formato de email nem de cartão, e erros saem como texto puro. |
| 11 | LOW | Nomes ilegíveis | `src/AppManager.js:29-33`, `src/utils.js:12, 17` | `u`, `e`, `p`, `cid`, `cc`, `AppManager`, `badCrypto`. |
| 12 | LOW | Código morto e magic numbers | `src/AppManager.js:2` (`totalRevenue` importado sem uso), `:46` (prefixo `"4"`), `src/utils.js:19` (`10000`) | Ruído que esconde regra de negócio (a "aprovação" de cartão é `startsWith("4")`). |

### Projeto 3 — `task-manager-api` (Python/Flask, gestão de tarefas)

15 arquivos, ~1.160 linhas. Já tem `models/`, `routes/`, `services/` e `utils/`, mas as fronteiras vazam: as rotas fazem consulta, regra e serialização, e os utilitários e constantes existentes não são usados.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | Segredos hardcoded | `app.py:13` (`SECRET_KEY`), `services/notification_service.py:7-10` (SMTP) | Credencial de e-mail e chave da app no repositório. |
| 2 | CRITICAL | Senha com MD5 sem sal e hash exposto na API | `models/user.py:27-32`, `models/user.py:21` | MD5 cai em segundos com rainbow table. `to_dict()` inclui o hash, que sai em `POST /users`, `GET /users/<id>` e na resposta do login. |
| 3 | HIGH | Token de autenticação falso | `routes/user_routes.py:210` | `'fake-jwt-token-' + id` é previsível, e nenhuma rota exige autenticação. |
| 4 | HIGH | Regra de negócio e serialização nas rotas | `routes/task_routes.py:11-63`, `routes/report_routes.py:12-101` | As rotas montam dicionários à mão, calculam atraso e estatísticas e acessam o ORM direto. Não existe camada de controller. |
| 5 | HIGH | `debug=True`, `0.0.0.0` e `create_all()` no import | `app.py:30-34` | O debugger fica exposto, e importar `app` (como faz o `seed.py`) já cria tabelas. |
| 6 | MEDIUM | Queries N+1 | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:55-68, 163` | `User.query.get`/`Category.query.get` por task, `len(u.tasks)` lazy por usuário e uma contagem por categoria. Relatórios fazem 10+ `COUNT` separados (`report_routes.py:15-28`). |
| 7 | MEDIUM | Regra de atraso duplicada 6 vezes | `task_routes.py:30-39, 71-80, 283-287`, `user_routes.py:171-180`, `report_routes.py:34-43, 132-135` | Já existe `Task.is_overdue()` (`models/task.py:50-60`) e ninguém usa. O mesmo vale para `utils/helpers.py:57-116` (`process_task_data`, `VALID_STATUSES`). |
| 8 | MEDIUM | APIs deprecated | `datetime.utcnow` em `models/*.py`, `routes/*.py`, `utils/helpers.py`, `seed.py`; `Model.query.get()` em 16 pontos | `utcnow()` está deprecated desde o Python 3.12 e `Query.get()` é legado no SQLAlchemy 2.x. Ambos emitem warning no ambiente atual. |
| 9 | MEDIUM | `except:` nu e validação que estoura 500 | `task_routes.py:62, 137, 204, 236`, `user_routes.py:130, 149`, `report_routes.py:186, 207, 221`; `task_routes.py:113` | O `except:` engole qualquer erro, inclusive `KeyboardInterrupt`. `priority: "alta"` gera `TypeError` (500), e `PUT /categories/<id>` sem corpo também. |
| 10 | LOW | Imports mortos | `app.py:7`, `task_routes.py:7`, `user_routes.py:6`, `report_routes.py:8`, `utils/helpers.py:3-7` | `os`, `sys`, `json`, `time`, `hashlib`, `math` importados sem uso. |
| 11 | LOW | Condicionais verbosos | `models/task.py:38-60`, `models/user.py:34-38` | `if x: return True else: return False` e escadas de `if` que cabem numa expressão. |
| 12 | LOW | `print` como log e magic numbers | `task_routes.py:149, 153, 219, 234`, `user_routes.py:83, 89, 147`; faixa `1..5` e listas de status repetidas | Logs sem nível. Regras duplicadas em literais. |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                          # o "prompt": 3 fases, formatos de saída e a pausa obrigatória
└── references/
    ├── project-analysis.md           # Fase 1: detecção de linguagem, framework, banco, domínio e arquitetura
    ├── anti-patterns-catalog.md      # Fase 2: 23 anti-patterns com sinais de detecção e severidade
    ├── report-template.md            # Fase 2: formato do relatório, com exemplo bom e exemplo ruim
    ├── mvc-guidelines.md             # Fase 3: camadas, estrutura-alvo por stack, regras de contrato
    ├── refactoring-playbook.md       # Fase 3: 18 transformações com código antes/depois
    └── validation.md                 # Fases 1 e 3: baseline, smoke test por endpoint, re-auditoria
```

| Área exigida | Arquivo |
|---|---|
| Análise de projeto | `project-analysis.md` |
| Catálogo de anti-patterns | `anti-patterns-catalog.md` |
| Template de relatório | `report-template.md` |
| Guidelines de arquitetura | `mvc-guidelines.md` |
| Playbook de refatoração | `refactoring-playbook.md` |
| (extra) Validação | `validation.md` |

### Decisões de design

- **O `SKILL.md` é o roteiro, as referências são o conhecimento.** O `SKILL.md` tem só o fluxo: o que fazer em cada fase, em que ordem e com que formato de saída. Ele diz *quando* ler cada referência (tabela no topo). Isso evita carregar 1.300 linhas de contexto de uma vez e deixa claro para o modelo qual conhecimento vale em qual momento.
- **A pausa da Fase 2 é uma regra explícita, com o porquê.** A instrução "PARE AQUI" lista as respostas aceitas (`y`, `sim`...) e define que uma resposta ambígua encerra a execução. A única escrita permitida antes da confirmação é o relatório no caminho passado como argumento (`/refactor-arch ../reports/audit-project-1.md`), que não toca no código.
- **Baseline antes, validação depois.** A Fase 1 sobe a aplicação original e registra o status de cada endpoint. A Fase 3 repete a chamada e compara. "Endpoints respondem corretamente" vira uma comparação objetiva, não uma impressão.
- **Contrato público preservado.** As guidelines definem o que não pode mudar (rotas, métodos, nomes de campos, status, comando de execução) e listam as únicas quebras aceitas: remover senha ou segredo da resposta, proteger **endpoints críticos** (rotas admin, exclusões, troca de papel e escrita em catálogo), provar a identidade em fluxos feitos em nome de um usuário e remover execução de SQL arbitrário. Toda quebra aparece no resumo final. **Todo finding CRITICAL e HIGH é corrigido por completo**, mesmo que isso mude o contrato. Só MEDIUM e LOW podem virar recomendação. Fica fora do escopo apenas exigir login para *ler* recursos públicos, como catálogo e health.
- **Rastreabilidade por ID.** Catálogo (`AP-xx`) → finding (`F-xx`) → transformação (`T-xx`). O resumo da Fase 3 diz o que foi feito para cada `F-xx`.

### Anti-patterns do catálogo

23 itens: 6 CRITICAL, 6 HIGH, 6 MEDIUM e 5 LOW. Cada um tem sinais de detecção concretos (o texto a procurar no código), não descrições genéricas.

| Severidade | Anti-patterns | Por que entraram |
|---|---|---|
| CRITICAL | Credenciais hardcoded, SQL Injection, God Class/File, endpoint admin desprotegido ou execução arbitrária, senha insegura, exposição de dados sensíveis | Todos aparecem em pelo menos um projeto. Os três últimos não estão no exemplo do enunciado, mas foram os achados mais graves da análise manual (`/admin/query`, `badCrypto`, cartão no log). |
| HIGH | Fat controller, estado global mutável, acoplamento sem DI, escrita sem transação, configuração insegura de execução, autenticação falsa | Cobrem as violações de MVC/SOLID da escala do enunciado e os problemas de integridade dos fluxos de pedido e checkout. |
| MEDIUM | Callback hell, N+1, validação ausente, erro genérico, duplicação, **APIs deprecated** | O item de deprecated tem tabela de API legada → substituto para Python, SQLAlchemy, Flask, Node e Express. |
| LOW | `print`/`console.log`, magic numbers, nomenclatura, código morto, condicionais verbosos | Legibilidade, sempre com exemplos reais do tipo de código encontrado. |

O catálogo também traz uma regra de ajuste de severidade (sobe um nível em fluxo de dinheiro, auth ou dados pessoais) e o que **não** é finding (placeholders em `.env.example`, queries com placeholder, ORM com `filter_by`), para reduzir falso positivo.

### Como a skill ficou agnóstica de tecnologia

- **Detecção por sinal, não por nome de projeto.** Tabelas de "sinal → conclusão" para manifestos (`requirements.txt`, `package.json`, `go.mod`, `pom.xml`...), frameworks (`Flask(__name__)`, `express()`, `@RestController`...) e bancos (`sqlite3.connect`, `':memory:'`, `db.Model`...).
- **Sinais escritos para várias linguagens.** Por exemplo, SQL Injection é "concatenação ou interpolação dentro de chamada de query", com exemplos em Python (`+`, f-string, `%`) e JS (template literal).
- **Estratégia de refatoração escolhida pela classificação da Fase 1.** Um projeto *Monolítico* recebe a estrutura MVC completa. Um projeto *Parcialmente em camadas* é evoluído: os pacotes que já fazem sentido ficam, entram as camadas que faltam, e nada é reorganizado por estética. Esse ponto é o que diferencia o projeto 3 dos outros dois.
- **Estrutura-alvo por stack** (Flask monolito, Flask parcial, Express, e um mapeamento para Spring) e um playbook com exemplos em Python e JavaScript.
- **Teste real:** a mesma pasta da skill foi copiada sem alteração para os três projetos.

### Desafios e como resolvi

1. **A Fase 1 sumiu da saída (iteração 1 → 2).** Na primeira rodada, a skill fez toda a análise da Fase 1 nos projetos 1 e 2, inclusive o baseline, mas não imprimiu o bloco `PHASE 1: PROJECT ANALYSIS`. Escreveu só "Fase 1: código lido (4 arquivos, 780 linhas)" e foi direto ao relatório. No projeto 3 o bloco saiu. A instrução "imprima o resumo" era fraca demais diante de uma Fase 2 longa. Na v2, o `SKILL.md` diz que o bloco é um entregável e não pode virar comentário de progresso, e que ele abre tanto o arquivo do relatório quanto a mensagem final da Fase 2. Essa mensagem é a que o humano lê para decidir e, em modo não interativo, é a única que aparece. Os projetos 1 e 2 foram revertidos ao código original e reexecutados do zero com a v2. Assim relatório e refatoração saem da mesma execução. O projeto 3 foi refeito do zero mais tarde, na iteração 3 (item 7).
2. **Segurança × contrato público.** Vários findings só se resolvem mudando a resposta da API: senha em `/usuarios`, `secret_key` no `/health`, `/admin/query` executando SQL. Sem uma regra, o modelo oscilava entre não corrigir e quebrar a API inteira. As guidelines passaram a listar exatamente quais quebras são aceitas e exigem que cada uma apareça em "Intentional Contract Changes". Na v1 e na v2, exigir autenticação em qualquer rota que antes era pública ficou fora do escopo, e foi isso que causou a reprovação descrita no item 7.
3. **Falsos positivos.** A regra "evidência antes de opinião" e o baseline em execução fizeram a própria skill corrigir um achado do projeto 3. O relatório dizia que apagar categoria deixava tasks órfãs. Na Fase 3 a skill testou, viu que o SQLAlchemy já zera o `category_id`, reclassificou o finding e atualizou o relatório antes de refatorar.
4. **Projeto parcialmente organizado.** Sem orientação, a tendência é jogar tudo em `src/` como nos monolitos. A classificação da Fase 1 (Monolítica / Parcialmente em camadas) passou a decidir a estratégia. No projeto 3 a skill manteve `models/`, `routes/` e `services/`, criou `controllers/`, `config/` e `middlewares/`, e separou categorias num Blueprint próprio.
5. **Validar sem sujar o repositório.** Os projetos criam `loja.db`/`tasks.db` no diretório. O `validation.md` manda rodar o baseline a partir de uma cópia descartável ou com o banco apontado para um arquivo temporário, e conferir `git status` no fim. Nenhum `.db` ou `__pycache__` ficou nos projetos.
6. **Confirmação em modo não interativo.** As execuções usaram `claude -p` (headless). A pausa da Fase 2 encerra a sessão com a pergunta `[y/n]`. Depois de revisar o relatório, a resposta foi enviada com `claude -p "y" --resume <session_id>`, que retoma a mesma conversa. É o mesmo fluxo do modo interativo, com o humano no meio.
7. **Revisão do professor: endpoints críticos abertos no projeto 3 (iteração 2 → 3).** A primeira entrega foi reprovada por um único ponto. No `task-manager-api`, o F-04 (CRITICAL) ficou como recomendação:
   - `PUT /users/<id>` aceitava trocar o `role` para `admin` sem credencial;
   - as exclusões de usuários, tasks e categorias seguiam sem nenhuma checagem;
   - a Fase 3 criou um token assinado no login, mas nenhuma rota o exigia.

   A causa estava na skill. A regra "exigir autenticação em rota pública quebra o contrato" valia para tudo, inclusive para o que é crítico. Na v3:
   - **O T-04 virou "Proteção de endpoints críticos".** Ele define o que é crítico (rotas admin, todo `DELETE` e toda troca de `role`/`tipo`/`active`, inclusive na criação de usuário) e a credencial a usar. Com login, é o token emitido pelo próprio login (`Authorization: Bearer`), com 401 sem token e 403 sem o papel exigido. Sem login, é `ADMIN_TOKEN`. O playbook traz o antes/depois do `PUT /users` e do `DELETE`.
   - **Nenhum CRITICAL pode virar recomendação** (`SKILL.md`, catálogo AP-04/AP-12 e guidelines). Token emitido e não exigido não resolve o finding.
   - **A validação chama cada endpoint crítico três vezes:** sem token, como usuário comum e como admin. O resumo da Fase 3 ganhou a linha `Critical endpoints protected`.

   Os projetos 1 e 3 foram revertidos ao código original e reexecutados do zero com a v3. O projeto 1 entrou também porque, pela regra nova, o `DELETE /produtos` e o `PUT /pedidos/<id>/status` dele também estavam abertos. O projeto 2 não tem login, e suas duas rotas críticas (`DELETE /api/users/:id` e o relatório admin) já exigiam `ADMIN_TOKEN`, que é a variante da regra para API sem login. Por isso não foi refeito naquela rodada.
8. **Segunda revisão: HIGH deixado como recomendação no projeto 2 (iteração 3 → 4).** A segunda entrega foi reprovada pelo F-12 (HIGH) do `ecommerce-api-legacy`. No checkout, quem conhece o e-mail de outra pessoa fazia matrícula e cobrança em nome dela. A skill deixou o item como recomendação, e o `checkoutController.js` reaproveitava o usuário existente sem conferir a senha, embora o `verifyPassword` já estivesse pronto em `utils/password.js`. O baseline confirmou: checkout com o e-mail do seed e senha errada → **200**, com matrícula criada.

   A causa era a mesma do item 7, um nível abaixo: a v3 proibia deixar CRITICAL aberto, mas um HIGH ainda podia virar recomendação. Na v4:
   - **Todo CRITICAL e todo HIGH é corrigido por completo** (`SKILL.md`, catálogo, template do relatório, guidelines e validação). Só MEDIUM e LOW podem ficar abertos, com motivo. Se a correção completa de um HIGH exige mudar o contrato, a mudança é feita e documentada.
   - **O AP-12 passou a cobrir quem age em nome de outro usuário** (OWASP API1/API2). Os sinais são: credencial recebida e ignorada (com `verifyPassword` pronto e não chamado), pedido ou matrícula para um `usuario_id`/e-mail vindo do payload, e conta de outro usuário lida ou alterada por qualquer um.
   - **O playbook ganhou o T-18, "conferir a credencial que o fluxo já recebe".** Se o fluxo recebe senha, ela é conferida com a mesma função do login antes de qualquer cobrança ou escrita, com 401 se estiver errada ou ausente. Se não recebe e a API tem login, exige o token do próprio usuário ou de um admin. Há antes/depois do checkout, do `POST /pedidos` e do `PUT /users/<id>`.
   - **Nenhuma escrita anônima em API com login.** Criar, alterar ou excluir catálogo, preço, estoque e categorias exige papel administrativo, e as demais escritas exigem usuário autenticado. Só cadastro de conta e login continuam públicos. Essa regra entrou depois da primeira rodada da v4 no projeto 1: ela resolveu o checkout e os pedidos, mas deixou `POST/PUT /produtos` abertos (qualquer um alterava preço), porque eu tinha escrito nas guidelines que proteger o catálogo era opcional.
   - **A validação passou a provar a identidade:** cada fluxo é chamado com a credencial correta, com a errada, sem credencial e com o token de outro usuário.

   Os três projetos foram revertidos ao código original e reexecutados do zero com a v4. Na revisão do relatório do projeto 1, aprovei a Fase 3 com um ajuste: o plano mantinha o `/admin/query` aceitando SELECT para admin, o que contradiz o T-04 (execução de SQL vinda do request não tem versão segura). A pasta da skill nos três projetos é a v4.

---

## C) Resultados

Ambiente das execuções: Claude Code 2.1.346 (modelo Claude Opus 5.5) em modo headless, Python 3.14 + Flask, Node.js 20.18. Os resultados abaixo são da skill v4, executada do zero nos três projetos.

### Resumo das auditorias

| Projeto | Stack detectada | Arquitetura detectada | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|---|---|
| 1. code-smells-project | Python + Flask 3.1.1 | Monolítica | 6 | 7 | 3 | 5 | **21** | [audit-project-1.md](reports/audit-project-1.md) |
| 2. ecommerce-api-legacy | JavaScript (Node 20) + Express 4.22.1 | Monolítica | 6 | 7 | 2 | 5 | **20** | [audit-project-2.md](reports/audit-project-2.md) |
| 3. task-manager-api | Python + Flask 3.0.0 | Parcialmente em camadas | 4 | 5 | 5 | 6 | **20** | [audit-project-3.md](reports/audit-project-3.md) |

Cobertura da análise manual: os relatórios encontraram **todos** os problemas da seção A, nos três projetos (14/14, 12/12 e 12/12). Alguns aparecem agrupados num finding só (ex.: código morto + magic numbers). Há também achados extras que eu não tinha anotado:
- quantidade negativa no pedido aumentava o estoque (projeto 1);
- `card` numérico derrubava o processo Node inteiro (projeto 2);
- qualquer cliente podia se promover a admin via `PUT /users/<id>` (projeto 3);
- pedidos e matrículas podiam ser feitos em nome de outro usuário (projetos 1 e 2).

### Antes × depois

**Projeto 1 — code-smells-project** (monolito → MVC completo em `src/`)

```
ANTES (4 arquivos, 780 linhas)        DEPOIS (37 arquivos .py, 1.292 linhas)
app.py         rotas + config + admin  app.py                  ponte: create_app() + run (python app.py)
controllers.py 17 handlers             .env.example / .gitignore
models.py      SQL + regra, 4 domínios src/app.py              composition root (create_app)
database.py    conexão global + seed   src/config/settings.py  configuração via ambiente
                                       src/database.py         conexão por request (g), schema, seed com hash
                                       src/models/             produto, usuario, pedido, relatorio, admin
                                       src/controllers/        produto, usuario, pedido, relatorio, sistema, admin
                                       src/views/              Blueprints por domínio (mesmas rotas) + guards
                                       src/services/           notification_service, token_service (token do login)
                                       src/middlewares/        auth (require_auth por papel / dono), error_handler
                                       src/utils/              constants, errors, permissions, validators
```

**Projeto 2 — ecommerce-api-legacy** (God Class → MVC completo)

```
ANTES (3 arquivos, 180 linhas)        DEPOIS (25 arquivos .js, 689 linhas)
src/app.js         bootstrap           src/app.js           composition root + boot (npm start igual)
src/AppManager.js  banco+rotas+regra   src/createApp.js     factory Express com injeção de dependências
src/utils.js       segredos + globais  src/config/          process.env com defaults de dev
                                       src/database/        conexão com Promises + transação, schema, seed com hash
                                       src/models/          user, course, enrollment, payment, auditLog, report
                                       src/controllers/     checkout (confere a senha recebida), report, user
                                       src/routes/          checkout, admin, user (express.Router)
                                       src/services/        paymentGateway (cartão mascarado no log)
                                       src/middlewares/     errorHandler + asyncHandler, requireAdmin
                                       src/validators/      checkout
                                       src/utils/           constants, errors, logger, password (scrypt + verifyPassword)
```

**Projeto 3 — task-manager-api** (evolução da estrutura existente)

```
ANTES (15 arquivos, 1.158 linhas)                DEPOIS (34 arquivos .py, 1.560 linhas)
app.py         config literal + create_all       app.py               create_app(settings) + injeção
models/        entidades sem regra, MD5          config/settings.py   (novo)
routes/        regra + ORM + serialização        models/              + is_overdue, hash seguro, agregações (report)
               (categorias dentro de reports)    controllers/         (novo) task, user, auth, report, category
services/      SMTP com senha literal, sem uso   routes/              finas; + auth, category, health
utils/helpers  funções/constantes sem uso        services/            notification (config injetada), token_service
                                                 middlewares/         (novo) auth (papel / dono), error_handler
                                                 utils/               constants, errors, validators, time
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** — Linguagem detectada corretamente | ✓ Python | ✓ JavaScript (Node 20) | ✓ Python |
| Framework detectado corretamente | ✓ Flask 3.1.1 | ✓ Express 4.22.1 | ✓ Flask 3.0.0 |
| Domínio descrito corretamente | ✓ E-commerce API | ✓ LMS API com checkout | ✓ Task Manager API |
| Número de arquivos condiz com a realidade | ✓ 4 | ✓ 3 | ✓ 15 |
| **Fase 2** — Relatório segue o template | ✓ | ✓ | ✓ |
| Cada finding com arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Ordenado CRITICAL → LOW | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ 21 | ✓ 20 | ✓ 20 |
| Detecção de APIs deprecated | ✓ seção presente (nenhuma API removida no Flask 3.1) | ✓ callbacks `sqlite3` → Promises | ✓ `datetime.utcnow`, `Query.get`, MD5 |
| Pausa e pede confirmação antes da Fase 3 | ✓ | ✓ | ✓ |
| **Fase 3** — Estrutura segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída (sem hardcoded) | ✓ `src/config/settings.py` | ✓ `src/config/index.js` | ✓ `config/settings.py` |
| Models abstraem os dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ `src/views/` | ✓ `src/routes/` | ✓ `routes/` |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ `app.py` → `src/app.py` | ✓ `src/app.js` | ✓ `app.py` |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem corretamente | ✓ 19/19 | ✓ 3/3 | ✓ 22/22 |
| (extra) Endpoints críticos protegidos | ✓ 9/9 (token do login) | ✓ 2/2 (`ADMIN_TOKEN`) | ✓ 12/12 (token do login) |
| (extra) Identidade provada nos fluxos em nome de um usuário | ✓ 3/3 (token do dono) | ✓ 1/1 (senha do checkout) | ✓ 6/6 (token do dono) |
| (extra) Nenhum CRITICAL ou HIGH aberto | ✓ 0 remanescentes | ✓ 0 remanescentes | ✓ só 1 LOW (senhas do seed de dev) |

### Aplicações rodando após a refatoração

Além da validação feita pela própria skill, rodei um smoke test independente, escrito antes da refatoração, com os mesmos casos sobre o código original e o refatorado. Nos projetos com login, o código refatorado foi exercitado três vezes: sem token, com o token de um usuário comum e com o token de um admin do seed. Os logs completos, com a matriz de status por cenário, estão em [`reports/validation-logs.md`](reports/validation-logs.md).

| Projeto | Admin: mesmo status do baseline | Sem token / usuário comum | Diferenças com admin (todas intencionais) |
|---|---|---|---|
| 1 | 23/25 | escritas, pedidos, dados de usuários e relatório: **401 / 403**; catálogo, cadastro e login seguem públicos | `O'Reilly`: 500 → **201**; login com `' OR '1'='1' --`: 200 (entrava como admin) → **401** |
| 2 | 8/9 | rotas admin sem `ADMIN_TOKEN`: **401** | checkout com o e-mail de outra pessoa e senha errada: 200 (matrícula + cobrança) → **401**; com a senha certa, continua 200 |
| 3 | 28/28 | tudo exceto `/`, `/health`, cadastro, login e listagem de categorias: **401**; usuário comum: **403** em admin e em dados de outra conta | — (o hash de senha saiu das respostas; o status não muda) |

Uma checagem extra, com o corpo completo de todas as respostas 2xx, não encontrou `senha`, `password`, `secret_key` nem hash nos três projetos. No projeto 3, os 5 `DeprecationWarning` do boot original (`datetime.utcnow`) zeraram.

Trecho do boot do projeto 1 refatorado:

```text
WARNING src.app: SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada reinício)
INFO __main__: Servidor iniciado em http://127.0.0.1:5000
 * Serving Flask app 'src.app'
 * Debug mode: off
200 GET    /produtos            {"dados":[{"ativo":1,"categoria":"informatica", ...
401 POST   /login               {"erro":"Email ou senha inválidos","sucesso":false}   ← payload de SQL injection
401 DELETE /produtos/11         {"erro":"Autenticação necessária","sucesso":false}    ← sem token
```

Trecho do projeto 2 refatorado. O número do cartão sai mascarado, e o checkout com senha errada não chega a cobrar:

```text
INFO LMS API rodando em http://127.0.0.1:3000 (development)
401 POST   /api/checkout        Credenciais inválidas                     ← e-mail de outra pessoa, senha errada
200 POST   /api/checkout        {"msg":"Sucesso","enrollment_id":3}       ← mesmo e-mail, senha correta
INFO Processando pagamento de 497 no cartão ****4444 { gatewayConfigured: false }
```

### Comportamento da skill em stacks diferentes

- **Detecção:** acertou stack, versão (inclusive a resolvida no `package-lock.json` para o `^4.18.2`), domínio e contagem de arquivos nos três projetos, sem ajuste por projeto.
- **Auditoria adaptada à stack:**
  - No Node, a skill declarou que **não** há SQL Injection (todas as queries usam `?`) e focou em callback hell, transação e cartão em log.
  - No Flask com SQL cru, SQL Injection foi o finding principal.
  - No Flask com ORM, o foco foi N+1, APIs deprecated do SQLAlchemy 2.x e duplicação.
- **Refatoração adaptada ao nível de organização:**
  - Os dois monolitos ganharam a estrutura MVC completa.
  - O projeto 3 foi evoluído no lugar. Os pacotes existentes ficaram, entraram `controllers/`, `config/` e `middlewares/`, e `routes/` virou camada View fina.
- **Idiomas nativos de cada stack:**
  - Flask: `create_app`, Blueprints, `flask.g` + `teardown_appcontext`, `werkzeug.security`, `joinedload`/`GROUP BY`.
  - Express: factories com injeção, `express.Router`, `asyncHandler`, `crypto.scrypt`, FKs com `ON DELETE CASCADE`.
- **Endpoints críticos protegidos e identidade provada nos três projetos.**
  - Com login (projetos 1 e 3), o guard usa o token assinado emitido pelo próprio login, e nenhuma escrita é anônima, exceto cadastro e login.
  - Sem login (projeto 2), as rotas admin usam `ADMIN_TOKEN`, e o checkout confere a senha que o próprio fluxo recebe antes de cobrar.
- **Nenhum CRITICAL ou HIGH ficou aberto em nenhum projeto.** O que restou é MEDIUM/LOW, listado no resumo de cada Fase 3.
- **Atenção para quem for usar:** os segredos que estavam no código original (`pk_live_...`, `senha_super_secreta_prod_123`, `minha-chave-super-secreta-123`) continuam no histórico do git e, num cenário real, teriam de ser rotacionados.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado (CLI `claude` ou extensão do VS Code).
- Python 3.10+ com `pip` (projetos 1 e 3) e Node.js 18+ com `npm` (projeto 2), para a skill conseguir subir as aplicações na validação.
- `curl` disponível no PATH.

### Executar a skill

A skill já está dentro de cada projeto. O argumento opcional é o caminho onde o relatório da Fase 2 será salvo.

```bash
git clone https://github.com/Patrick-Isidoro/mba-ia-refactor-projects-skill.git
cd mba-ia-refactor-projects-skill

# Projeto 1
cd code-smells-project
pip install -r requirements.txt
claude "/refactor-arch ../reports/audit-project-1.md"
# revise o relatório e responda "y" para executar a Fase 3

# Projeto 2
cd ../ecommerce-api-legacy
npm install
claude "/refactor-arch ../reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
pip install -r requirements.txt
claude "/refactor-arch ../reports/audit-project-3.md"
```

Para rodar a skill de novo sobre o código **original**, volte os arquivos do projeto ao commit base (`git checkout 6d1ce62 -- <projeto>`) e copie a skill de volta para dentro dele.

Modo não interativo (como as execuções deste repositório foram feitas): `claude -p "/refactor-arch ../reports/audit-project-1.md"` para as Fases 1 e 2, depois `claude -p "y" --resume <session_id>` para a Fase 3.

### Validar a refatoração

A Fase 3 já valida sozinha (boot + todos os endpoints contra o baseline). Para conferir manualmente depois:

```bash
# Projeto 1 — http://127.0.0.1:5000
cd code-smells-project
SEED_ADMIN_PASSWORD=admin123 SEED_CLIENTE_PASSWORD=123456 python app.py   # senhas do seed vêm do ambiente (.env.example)
curl -s http://127.0.0.1:5000/produtos                                    # catálogo continua público
curl -s -X POST http://127.0.0.1:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "'"'"' OR '"'"'1'"'"'='"'"'1'"'"' --", "senha": "x"}'     # esperado: 401
curl -s -X PUT http://127.0.0.1:5000/produtos/1 -H 'Content-Type: application/json' \
  -d '{"nome": "Notebook", "preco": 1, "estoque": 1, "categoria": "informatica"}'   # esperado: 401 sem token
curl -s -X POST http://127.0.0.1:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "admin@loja.com", "senha": "admin123"}'                  # admin do seed → dados.token
curl -s -X DELETE http://127.0.0.1:5000/produtos/10 -H "Authorization: Bearer <token>"   # esperado: 200

# Projeto 2 — http://127.0.0.1:3000 (exemplos em api.http)
cd ../ecommerce-api-legacy
ADMIN_TOKEN=troque-me npm start
curl -s -X POST http://127.0.0.1:3000/api/checkout -H 'Content-Type: application/json' \
  -d '{"usr":"X","eml":"leonan@fullcycle.com.br","pwd":"errada","c_id":2,"card":"4111222233334444"}'   # esperado: 401
curl -s -X POST http://127.0.0.1:3000/api/checkout -H 'Content-Type: application/json' \
  -d '{"usr":"Leonan","eml":"leonan@fullcycle.com.br","pwd":"123","c_id":2,"card":"4111222233334444"}' # esperado: 200
curl -s http://127.0.0.1:3000/api/admin/financial-report -H 'Authorization: Bearer troque-me'          # esperado: 200

# Projeto 3 — http://127.0.0.1:5000
cd ../task-manager-api
cp .env.example .env                      # opcional: este projeto carrega .env (python-dotenv)
python seed.py && python app.py
curl -s -X PUT http://127.0.0.1:5000/users/2 -H 'Content-Type: application/json' \
  -d '{"role": "admin"}'                                                  # esperado: 401 sem token
curl -s -X POST http://127.0.0.1:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "maria@email.com", "password": "abcd"}'                  # usuário comum → token
curl -s -X DELETE http://127.0.0.1:5000/users/3 -H "Authorization: Bearer <token da maria>"   # esperado: 403
curl -s -X POST http://127.0.0.1:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "joao@email.com", "password": "1234"}'                   # admin do seed → token
curl -s http://127.0.0.1:5000/tasks -H "Authorization: Bearer <token do joao>"            # esperado: 200
curl -s -X DELETE http://127.0.0.1:5000/tasks/1 -H "Authorization: Bearer <token do joao>"    # esperado: 200
```

O que conferir: a aplicação sobe sem traceback, os endpoints do inventário respondem com o mesmo status de antes (tabela em `reports/validation-logs.md`), e nenhuma resposta traz senha, hash ou segredo. As variáveis de cada projeto estão documentadas no `.env.example` e no README do projeto.

### Ordem sugerida

1. Ler a seção A deste README e o relatório de cada projeto em `reports/`.
2. Rodar a skill no projeto 1 (monolito Python), depois no 2 (troca de stack) e por fim no 3 (projeto já parcialmente organizado).
3. Em cada projeto, validar com os comandos acima e comparar com os logs em `reports/validation-logs.md`.
