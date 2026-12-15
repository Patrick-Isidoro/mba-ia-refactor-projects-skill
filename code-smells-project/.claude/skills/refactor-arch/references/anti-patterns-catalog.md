# Catálogo de Anti-patterns — Fase 2

Cada item tem: severidade padrão, por que importa, **sinais de detecção** (o que procurar no código, em
qualquer stack) e o padrão de correção no playbook (`T-xx`). Os exemplos de sinal cobrem Python e
JavaScript; traduza para a stack do projeto.

## Escala de severidade

| Severidade | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou arquitetura: expõe dados sensíveis, permite injeção/execução arbitrária, ou viola completamente a separação de responsabilidades (God Class com banco + regra + rotas). |
| **HIGH** | Forte violação de MVC/SOLID que dificulta manutenção e testes: regra de negócio em controller/rota, acoplamento sem DI, estado global mutável, operações sem atomicidade. |
| **MEDIUM** | Padronização, duplicação ou performance moderada: N+1, validação ausente, tratamento de erro inconsistente, APIs deprecated. |
| **LOW** | Legibilidade: nomes ruins, magic numbers, `print` no lugar de logger, imports mortos. |

Ajuste de severidade: suba um nível quando o problema está num fluxo de dinheiro, autenticação ou dados
pessoais; desça um nível quando o código afetado é inalcançável ou só roda em script de desenvolvimento.
Explique o ajuste na descrição do finding.

Consequência da severidade na Fase 3: **CRITICAL e HIGH são sempre corrigidos por completo**. Nunca
rebaixe a severidade de um finding só para poder deixá-lo aberto. Apenas MEDIUM e LOW podem ficar como
recomendação, com motivo.

## Resumo

| ID | Anti-pattern | Severidade | Playbook |
|---|---|---|---|
| AP-01 | Credenciais e segredos hardcoded | CRITICAL | T-01 |
| AP-02 | SQL Injection (query montada com string) | CRITICAL | T-02 |
| AP-03 | God Class / God File | CRITICAL | T-03 |
| AP-04 | Endpoint crítico sem proteção (admin, exclusão, troca de privilégio) ou execução arbitrária | CRITICAL | T-04 |
| AP-05 | Armazenamento inseguro de senha | CRITICAL | T-05 |
| AP-06 | Exposição de dados sensíveis em respostas ou logs | CRITICAL | T-06 |
| AP-07 | Regra de negócio em controller/rota (Fat Controller) | HIGH | T-07 |
| AP-08 | Estado global mutável | HIGH | T-08 |
| AP-09 | Acoplamento forte sem injeção de dependência | HIGH | T-08 |
| AP-10 | Escrita multi-etapa sem transação / integridade referencial | HIGH | T-09 |
| AP-11 | Configuração insegura de execução (debug, bind, CORS aberto) | HIGH | T-01 |
| AP-12 | Autenticação falsa ou ausente em fluxo sensível (inclui agir em nome de outro usuário) | HIGH | T-06 + T-04 + T-18 |
| AP-13 | Callback hell / fluxo assíncrono aninhado | MEDIUM | T-10 |
| AP-14 | Queries N+1 e agregações repetidas | MEDIUM | T-11 |
| AP-15 | Validação de entrada ausente ou inconsistente | MEDIUM | T-12 |
| AP-16 | Tratamento de erro genérico, silencioso ou que vaza detalhes | MEDIUM | T-13 |
| AP-17 | Código duplicado (serialização, regras repetidas) | MEDIUM | T-07 / T-14 |
| AP-18 | Uso de APIs deprecated | MEDIUM | T-15 |
| AP-19 | `print`/`console.log` no lugar de logging | LOW | T-16 |
| AP-20 | Magic numbers e strings | LOW | T-14 |
| AP-21 | Nomenclatura ruim | LOW | T-17 |
| AP-22 | Imports, variáveis e código mortos | LOW | T-17 |
| AP-23 | Condicionais verbosos e aninhamento desnecessário | LOW | T-17 |

---

## CRITICAL

### AP-01 — Credenciais e segredos hardcoded
**Por que importa:** quem tem acesso ao repositório tem acesso à produção; segredo commitado precisa ser
rotacionado.
**Sinais:**
- Atribuição literal a chaves com nome sensível: `SECRET_KEY`, `password`, `pass`, `pwd`, `token`,
  `api_key`, `apiKey`, `secret`, `dbPass`, `paymentGatewayKey`, `smtp`, `email_password`.
- Prefixos de chave real: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xox`.
- Objeto `config = { ... }` com literais de credencial; `app.config['SECRET_KEY'] = '...'`.
- Atributo de classe de serviço com senha (`self.email_password = '...'`).
**Não é finding:** placeholders em `.env.example`; senhas de seed de desenvolvimento usadas só em script de
seed (reporte como LOW se forem triviais).

### AP-02 — SQL Injection
**Por que importa:** permite ler ou alterar qualquer dado, inclusive autenticar sem senha
(`' OR '1'='1' --`).
**Sinais:**
- Concatenação ou interpolação dentro de chamada de query: `execute("... " + x)`, `execute(f"... {x}")`,
  `execute("... %s" % x)`, `` db.run(`... ${x}`) ``, `"WHERE id = " + str(id)`.
- Query montada incrementalmente com `+=` contendo valor de entrada (`query += " AND nome LIKE '%" + termo`).
- Valor vindo de `request.*`/`req.*` chegando à query sem placeholder (`?`, `%s`, `:nome`, `$1`).
**Não é finding:** queries com placeholder e parâmetros separados; ORM com filtros (`filter_by`, `.where`).
Liste **todas** as funções afetadas no mesmo finding.

### AP-03 — God Class / God File
**Por que importa:** impossível testar em isolamento; qualquer mudança afeta tudo.
**Sinais:**
- Um arquivo/classe com 3+ responsabilidades da tabela de mapeamento (rotas + SQL + regra + config + infra).
- Classe "Manager"/"Helper"/"Utils" que cria conexão, define schema, registra rotas e processa pagamento.
- Arquivo de "models" com funções de vários domínios (produtos, usuários, pedidos, relatórios) misturando
  SQL, cálculo e formatação de resposta.
- Arquivo > ~300 linhas ou função > ~50 linhas com vários níveis de aninhamento.
Informe o intervalo de linhas (`arquivo:1-350`).

### AP-04 — Endpoint crítico sem proteção ou execução arbitrária
**Por que importa:** qualquer cliente pode apagar dados, se promover a admin ou executar comandos.
**Sinais:**
- Rotas `/admin/*`, `reset`, `drop`, `delete-all` sem verificação de autenticação/autorização.
- Endpoint que recebe SQL, comando ou código do corpo da requisição e executa (`execute(dados["sql"])`,
  `eval(`, `exec(`, `child_process.exec(req.body...)`).
- Qualquer `DELETE` (ou rota equivalente de exclusão) sem autenticação, de qualquer recurso.
- Troca de privilégio sem autorização: `PUT/PATCH` que grava `role`, `tipo`, `is_admin`, `active` vindo do
  payload (`user.role = data['role']`), ou criação de usuário que aceita `role` do payload.
- API que tem papéis (`role`, `tipo`, `admin`) mas nenhuma rota consulta o papel.
- Escrita anônima em API que tem login: `POST/PUT/PATCH` de catálogo, preço, estoque, categorias ou
  recursos do domínio sem nenhum guard (qualquer pessoa altera o preço de um produto). Exceções legítimas:
  cadastro de conta e login.
**Correção obrigatória (T-04):** este finding nunca vira recomendação. Liste no finding cada endpoint
crítico encontrado (método + rota + arquivo:linha), porque a Fase 3 protege e valida um a um.

### AP-05 — Armazenamento inseguro de senha
**Por que importa:** vazamento do banco vira vazamento de senhas reutilizadas em outros serviços.
**Sinais:**
- Coluna de senha gravada com o valor recebido (`INSERT ... senha ... VALUES (... senha ...)`).
- Hash rápido/sem sal: `md5`, `sha1`, `sha256` direto, `hashlib.md5(pwd)`, `crypto.createHash('md5')`.
- "Criptografia" caseira: base64, loops concatenando substrings, funções chamadas `badCrypto`, `encode`.
- Comparação de senha em SQL (`WHERE email = ? AND senha = ?`) ou por `==` sem função de tempo constante.
- Senha default atribuída quando o usuário não envia (`pwd || "123456"`).

### AP-06 — Exposição de dados sensíveis em respostas ou logs
**Por que importa:** dado sensível sai do perímetro sem que ninguém peça.
**Sinais:**
- Serialização que inclui `senha`/`password`/hash (`to_dict` com `'password': self.password`,
  `SELECT *` devolvido direto).
- Endpoint de health/status devolvendo `secret_key`, `db_path`, `debug`, variáveis de ambiente.
- Log com número de cartão, senha, token ou chave (`console.log(\`Processando cartão ${cc} na chave ${key}\`)`).
- Mensagem de exceção crua devolvida ao cliente (`return {"erro": str(e)}`), que vaza SQL e caminhos
  (registre como AP-16 se for o único problema).

---

## HIGH

### AP-07 — Regra de negócio em controller/rota (Fat Controller)
**Por que importa:** a regra fica presa ao HTTP, não pode ser reutilizada nem testada sem servidor.
**Sinais:**
- Handler de rota com cálculo de domínio (totais, descontos, taxas de conclusão, "está atrasada?"),
  decisões de estado (`if status == 'aprovado': ...`) ou aprovação de pagamento (`cc.startsWith("4")`).
- Handler que faz SQL/ORM diretamente e também valida, calcula e formata.
- Handlers com mais de ~30 linhas.
- Efeitos colaterais de domínio no controller (envio de e-mail/SMS, ajuste de estoque).

### AP-08 — Estado global mutável
**Por que importa:** acoplamento invisível, condições de corrida e testes que interferem entre si.
**Sinais:**
- `global x` em Python; variável de módulo reatribuída (`db_connection = None` + `global db_connection`).
- Objetos de módulo mutáveis compartilhados (`let globalCache = {}`, `let totalRevenue = 0`, listas
  acumuladas em atributo de serviço instanciado uma vez).
- Conexão de banco única compartilhada entre threads (`check_same_thread=False`).

### AP-09 — Acoplamento forte sem injeção de dependência
**Por que importa:** impossível trocar implementação (banco, gateway, SMTP) ou usar fakes em testes.
**Sinais:**
- Classe cria suas dependências no construtor (`this.db = new sqlite3.Database(...)`,
  `smtplib.SMTP(...)` dentro do método de negócio).
- Módulos importam a conexão global direto (`from database import get_db` em todo lugar).
- App criada em nível de módulo sem factory (`app = Flask(__name__)` + config literal), impedindo configurar
  outro ambiente para teste.

### AP-10 — Escrita multi-etapa sem transação / integridade referencial
**Por que importa:** falha no meio deixa dados inconsistentes (pedido sem itens, matrícula sem pagamento,
estoque baixado sem pedido).
**Sinais:**
- Sequência de `INSERT`/`UPDATE` relacionados sem `BEGIN/COMMIT/ROLLBACK` ou `with conn:`/`session` único.
- `return` de erro no meio de um loop depois de escritas já feitas.
- Verificação e escrita separadas sem lock (checa estoque, depois decrementa em outra query).
- `DELETE` de registro pai sem tratar filhos (matrículas e pagamentos órfãos; tasks apagadas uma a uma sem
  cascade) ou com mensagem admitindo a inconsistência.

### AP-11 — Configuração insegura de execução
**Por que importa:** debugger interativo exposto permite execução remota de código.
**Sinais:** `debug=True`/`DEBUG = True` fixo, `app.run(host="0.0.0.0", debug=True)`, `CORS(app)` sem
origens, porta e URIs fixas no código, `NODE_ENV` ignorado.

### AP-12 — Autenticação falsa ou ausente em fluxo sensível
**Por que importa:** o cliente acredita estar protegido, e qualquer pessoa age em nome de outra
(OWASP API1 — Broken Object Level Authorization; API2 — Broken Authentication).
**Sinais:**
- Token previsível (`'fake-jwt-token-' + id`) ou login que devolve o usuário sem emitir credencial.
- **Credencial recebida e ignorada:** o fluxo recebe senha (`pwd`, `senha`, `password`) mas, quando o
  usuário identificado pelo e-mail/id já existe, segue sem conferi-la (`if (user) { processar(user.id) }`
  sem `verifyPassword`). Sinal forte: existe função de verificação no projeto (`verifyPassword`,
  `check_password`) e o fluxo não a chama.
- **Ação em nome de um usuário identificado só pelo payload:** compra, pedido, matrícula, pagamento ou
  cobrança criados para `usuario_id`/`user_id`/`email` vindo do corpo, sem prova de que quem chama é
  esse usuário.
- **Conta de um usuário acessível por qualquer um:** `PUT/PATCH /users/<id>` (nome, e-mail, senha),
  `GET /users/<id>`, `GET /usuarios`, `GET /pedidos/usuario/<id>`, `GET /users/<id>/tasks` e relatórios
  por usuário sem checar se quem chama é o dono ou admin (trocar o e-mail de outra conta = tomada de conta).
**Correção (obrigatória — HIGH nunca vira recomendação):** emitir token assinado no login (T-06), exigi-lo
nos endpoints críticos (T-04) e provar a identidade em todo fluxo que age em nome de um usuário (T-18):
conferir a credencial que o fluxo já recebe; se ele não recebe credencial e a API tem login, exigir o token
e aceitar só o próprio usuário ou admin. Token emitido e não exigido mantém o finding aberto.
**O que não é este finding:** **leituras** de recursos públicos que não pertencem a um usuário (catálogo
de produtos e cursos, categorias, health). Escritas nesses recursos não são públicas: são AP-04 (papel
administrativo, T-04).

---

## MEDIUM

### AP-13 — Callback hell / fluxo assíncrono aninhado
**Sinais:** 3+ níveis de callbacks aninhados (`db.get(..., (err, x) => { db.run(..., function(err) { ...`),
contadores manuais para saber quando terminou (`pending--; if (pending === 0) res.json(...)`), erros de
callback ignorados (`(err, rows) => {` sem checar `err`), `const self = this` para fugir do escopo.
Suba para HIGH quando o fluxo aninhado é o de pagamento/checkout.

### AP-14 — Queries N+1 e agregações repetidas
**Sinais:**
- Query dentro de loop sobre resultado de outra query (`for row in rows: cursor.execute(... row["id"])`,
  `forEach(c => db.all(... c.id ...))`, `User.query.get(t.user_id)` dentro de `for t in tasks`).
- Acesso a relacionamento lazy dentro de loop (`len(u.tasks)`).
- Uma query `COUNT` por valor de enum (`filter_by(status='pending').count()`, depois `'done'`, ...) em vez de
  `GROUP BY`.
- Carregar a tabela inteira para contar em Python (`Task.query.all()` + loop com contador).

### AP-15 — Validação de entrada ausente ou inconsistente
**Sinais:** acesso direto a campo do corpo sem checar tipo (`dados["preco"] < 0` com string quebra com 500),
`request.get_json()` usado sem checar `None`, regras diferentes para criar e atualizar o mesmo recurso,
validação de e-mail/limites copiada em várias rotas, função de validação existente em `utils` e não usada.

### AP-16 — Tratamento de erro genérico, silencioso ou que vaza detalhes
**Sinais:** `except:` nu, `except Exception as e: return {"erro": str(e)}, 500` repetido em todo handler,
`catch` vazio, callback que ignora `err`, ausência de handler central (`@app.errorhandler`,
middleware `(err, req, res, next)`), erros diferentes devolvidos com formatos diferentes.

### AP-17 — Código duplicado
**Sinais:** o mesmo dicionário de serialização montado em 3+ lugares, a mesma regra (ex.: "task atrasada")
reimplementada em várias rotas apesar de existir método no model, listas de valores válidos repetidas,
blocos de validação idênticos em criar/atualizar.

### AP-18 — Uso de APIs deprecated
**Por que importa:** quebra em upgrade de versão e emite warnings que escondem problemas reais.
Compare as chamadas com a tabela e com a versão instalada. Reporte cada API encontrada com o substituto.

| Stack | Deprecated / legado | Substituto moderno |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy ≥ 2.0 / Flask-SQLAlchemy ≥ 3 | `Model.query.get(id)` (`Query.get`) | `db.session.get(Model, id)` |
| SQLAlchemy ≥ 2.0 | `engine.execute()`, `session.query(...)` em código novo, `declarative_base` de `sqlalchemy.ext.declarative` | `with engine.connect()`, `select()`, `sqlalchemy.orm.DeclarativeBase` |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder`, `app.json_encoder` | lógica no `create_app`, `app.json` provider |
| Python | `pkg_resources`, `imp`, `asyncio.get_event_loop()` fora de loop, `distutils` | `importlib.metadata`, `importlib`, `asyncio.run`, `setuptools` |
| Python (segurança) | `hashlib.md5`/`sha1` para senha | `werkzeug.security`, `hashlib.scrypt`, `bcrypt`/`argon2` |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` |
| Node.js | `url.parse()`, `querystring` | `new URL()`, `URLSearchParams` |
| Node.js | `fs.exists()`, `util.isArray()` e demais `util.is*` | `fs.existsSync`/`fs.promises.access`, `Array.isArray` |
| Node.js | `crypto.createCipher()` | `crypto.createCipheriv()` |
| Express | `body-parser` separado, `req.param()`, `res.send(status)`, `res.json(obj, status)` | `express.json()`, `req.params/query/body`, `res.status(s).send()` |
| Node (estilo) | API de callbacks em fluxo novo (`sqlite3` callbacks, `fs.readFile(cb)`) | `util.promisify`, `fs/promises`, `async/await` |
| Bibliotecas | `request` (npm), `moment` | `fetch` nativo / `undici`, `Intl` / `date-fns` / `dayjs` |

Severidade: MEDIUM quando a API já emite warning ou será removida na versão em uso; LOW quando é apenas
estilo legado. Se nenhuma API deprecated for encontrada, declare isso no relatório.

---

## LOW

### AP-19 — `print`/`console.log` no lugar de logging
**Sinais:** `print(` / `console.log(` em código de aplicação (fora de scripts CLI/seed), mensagens simulando
integrações (`print("ENVIANDO EMAIL ...")`), banners de boot.

### AP-20 — Magic numbers e strings
**Sinais:** limiares de negócio literais (`if faturamento > 10000: desconto = faturamento * 0.1`), listas de
status/categorias/roles inline, faixas (`1..5`, `len(nome) > 200`), portas, nomes de arquivo de banco,
constantes definidas em `utils` mas não usadas.

### AP-21 — Nomenclatura ruim
**Sinais:** variáveis de uma letra fora de loops curtos (`u`, `e`, `p`, `cc`), abreviações de payload
(`usr`, `eml`, `pwd`, `c_id`), nomes que não dizem o que fazem (`AppManager`, `badCrypto`, `logAndCache`,
`process_task_data`), variável `id` sombreando builtin, mistura de idiomas inconsistente no mesmo módulo.
Campos do payload público mantêm o nome (contrato); renomeie apenas as variáveis internas.

### AP-22 — Imports, variáveis e código mortos
**Sinais:** imports não usados (`import os, sys, json, time`), variáveis exportadas e nunca lidas
(`totalRevenue`), funções utilitárias sem chamador, `import` dentro de função sem motivo, `cursor.execute("SELECT 1")`
sem uso do resultado.

### AP-23 — Condicionais verbosos e aninhamento desnecessário
**Sinais:** `if cond: return True else: return False`, `if` aninhados em escada que viram uma expressão
booleana, `type(x) == list` em vez de `isinstance`, `x = x + 1` em contadores dentro de loop que poderiam
ser agregação.
