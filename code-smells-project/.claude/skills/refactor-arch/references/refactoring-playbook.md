# Playbook de Refatoração — Fase 3

Cada padrão traz: quando aplicar (anti-patterns do catálogo), passos e exemplo antes/depois. Os exemplos
alternam Python/Flask e Node/Express; aplique o equivalente na stack do projeto. A ordem recomendada de
execução está no fim do arquivo.

| ID | Transformação | Resolve |
|---|---|---|
| T-01 | Extrair configuração para módulo + variáveis de ambiente | AP-01, AP-11 |
| T-02 | Parametrizar queries | AP-02 |
| T-03 | Quebrar God Class/File em Model, Controller e View | AP-03 |
| T-04 | Proteger ou remover endpoints administrativos perigosos | AP-04 |
| T-05 | Hash de senha seguro com migração | AP-05 |
| T-06 | Serialização segura e logs sem dados sensíveis | AP-06, AP-12 |
| T-07 | Mover regra de negócio do controller/rota para o model | AP-07, AP-17 |
| T-08 | Injeção de dependência e fim do estado global | AP-08, AP-09 |
| T-09 | Transação em escrita multi-etapa e integridade referencial | AP-10 |
| T-10 | Callbacks aninhados → async/await | AP-13 |
| T-11 | Eliminar N+1 com JOIN/eager loading e GROUP BY | AP-14 |
| T-12 | Validação de entrada centralizada | AP-15 |
| T-13 | Error handling centralizado | AP-16 |
| T-14 | Constantes nomeadas e enums | AP-20, AP-17 |
| T-15 | Substituir APIs deprecated | AP-18 |
| T-16 | `print`/`console.log` → logger | AP-19 |
| T-17 | Limpeza: nomes, imports mortos, condicionais | AP-21, AP-22, AP-23 |

---

## T-01 — Configuração em módulo + variáveis de ambiente

1. Crie `config/settings.py` (ou `config/index.js`) que lê `os.environ`/`process.env`.
2. Segredos não têm default fixo: em dev, gere um valor aleatório e avise no log; nunca commite valor real.
3. `debug`, `host`, `port`, URI do banco e origens de CORS também vêm da config.
4. Crie `.env.example` com todas as chaves. Se `python-dotenv`/`dotenv` já for dependência, carregue o `.env`.

**Antes (Python)**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
**Depois**
```python
# src/config/settings.py
import os
import secrets
from dataclasses import dataclass, field

def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes"}

@dataclass(frozen=True)
class Settings:
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY") or secrets.token_hex(32))
    debug: bool = field(default_factory=lambda: _bool("FLASK_DEBUG"))
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "5000")))
    database_path: str = field(default_factory=lambda: os.getenv("DATABASE_PATH", "loja.db"))

# app.py
settings = Settings()
app.run(host=settings.host, port=settings.port, debug=settings.debug)
```

**Antes (Node)**
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_1234567890abcdef", port: 3000 };
```
**Depois**
```js
// src/config/index.js
module.exports = Object.freeze({
  port: Number(process.env.PORT || 3000),
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  dbPath: process.env.DB_PATH || ':memory:',
});
```

## T-02 — Queries parametrizadas

Substitua toda concatenação/interpolação por placeholders do driver. Para filtros dinâmicos, acumule
cláusulas e parâmetros em listas separadas.

**Antes**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")

query = "SELECT * FROM produtos WHERE 1=1"
if termo:
    query += " AND (nome LIKE '%" + termo + "%')"
```
**Depois**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))  # senha verificada por hash (T-05)

clauses, params = ["1=1"], []
if termo:
    clauses.append("(nome LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
cursor.execute(f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}", params)
```
(Apenas os fragmentos fixos são interpolados; os valores vão em `params`.)

**Node:** `db.get("SELECT * FROM users WHERE email = ?", [email])`.

## T-03 — Quebrar God Class/File em camadas

1. Liste as funções/métodos do arquivo e marque a responsabilidade de cada uma (ver `project-analysis.md`).
2. Crie um model por domínio com as funções de dados; um controller por domínio com a orquestração; um
   arquivo de rotas por domínio.
3. O composition root registra as rotas. Apague o arquivo original quando estiver vazio.

**Antes (classe Node que faz tudo)**
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* CREATE TABLE + seeds */ }
  setupRoutes(app) {
    app.post('/api/checkout', (req, res) => { /* validação + SQL + pagamento + auditoria */ });
  }
}
```
**Depois**
```js
// src/routes/checkoutRoutes.js — View
const router = require('express').Router();
module.exports = (controller) => router.post('/checkout', asyncHandler(controller.checkout));

// src/controllers/checkoutController.js — Controller
module.exports = ({ courseModel, userModel, enrollmentModel, paymentService }) => ({
  async checkout(req, res) {
    const input = validateCheckout(req.body);
    const course = await courseModel.findActiveById(input.courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');
    const result = await enrollmentModel.enrollWithPayment({ /* ... */ });
    res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
  },
});

// src/models/courseModel.js — Model
module.exports = (db) => ({
  findActiveById: (id) => db.get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]),
});
```

**Python:** `models.py` com funções de 4 domínios vira `models/produto_model.py`, `models/usuario_model.py`,
`models/pedido_model.py`, `models/relatorio_model.py`; `controllers.py` vira um controller por domínio;
as chamadas `app.add_url_rule(...)` viram Blueprints em `views/`.

## T-04 — Endpoints administrativos perigosos

Execução arbitrária (SQL/código vindo do request) não tem versão segura: remova a capacidade. Endpoints
destrutivos legítimos ficam atrás de um guard configurável e desligado por padrão.

**Antes**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json().get("sql", ""))
```
**Depois**
```python
# src/middlewares/auth.py
def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config["ADMIN_TOKEN"]
        provided = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(provided, expected):
            raise ForbiddenError("Endpoint administrativo desabilitado ou token inválido")
        return view(*args, **kwargs)
    return wrapper

@admin_bp.post("/admin/reset-db")
@require_admin_token
def reset_db():
    return jsonify(admin_controller.reset_database()), 200

# /admin/query: a rota continua registrada para não virar 404 silencioso, mas só responde 403
# (ou 410 Gone) explicando que execução de SQL arbitrário foi removida.
```

## T-05 — Hash de senha seguro

Use a biblioteca de hash de senha já disponível na stack, sem adicionar dependência quando possível:
Python/Flask → `werkzeug.security` (vem com Flask); Node → `crypto.scrypt` nativo. Senhas legadas
(texto puro ou MD5) são verificadas uma vez no formato antigo e regravadas no novo formato no login
bem-sucedido.

**Antes**
```python
def set_password(self, pwd):
    self.password = hashlib.md5(pwd.encode()).hexdigest()
```
**Depois**
```python
from werkzeug.security import check_password_hash, generate_password_hash

def set_password(self, raw: str) -> None:
    self.password = generate_password_hash(raw)

def check_password(self, raw: str) -> bool:
    return check_password_hash(self.password, raw)
```

**Antes (Node)**
```js
function badCrypto(pwd) { let hash = ""; for (let i = 0; i < 10000; i++) hash += Buffer.from(pwd).toString('base64').substring(0, 2); return hash.substring(0, 10); }
```
**Depois**
```js
const crypto = require('crypto');
function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, 64).toString('hex');
  return `scrypt$${salt}$${derived}`;
}
function verifyPassword(password, stored) {
  const [, salt, expected] = stored.split('$');
  const derived = crypto.scryptSync(password, salt, 64);
  return crypto.timingSafeEqual(derived, Buffer.from(expected, 'hex'));
}
```
Se o usuário não envia senha, **não** invente uma default: rejeite com 400 ou crie a conta sem credencial
utilizável, conforme o contrato.

## T-06 — Serialização segura e logs limpos

**Antes**
```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}

return jsonify({"status": "ok", "secret_key": "minha-chave-super-secreta-123", "debug": True})
```
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
**Depois**
```python
def to_dict(self) -> dict:
    return {"id": self.id, "email": self.email, "role": self.role}  # sem hash

return jsonify({"status": "ok", "database": "connected", "counts": counts})
```
```js
logger.info('Processando pagamento', { cardLast4: card.slice(-4) });
```
Para autenticação falsa (`'fake-jwt-token-' + id`), troque por token assinado com a `SECRET_KEY`
(`itsdangerous.URLSafeTimedSerializer` no Flask, `crypto.createHmac` no Node) mantendo o campo `token`.

## T-07 — Regra de negócio sai do controller/rota

**Antes (regra repetida em 4 rotas)**
```python
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
```
**Depois**
```python
# models/task.py
def is_overdue(self, now: datetime | None = None) -> bool:
    now = now or utcnow()
    return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

# controller
data = task.to_dict()
data["overdue"] = task.is_overdue()
```

**Antes (desconto calculado no meio da query de relatório)**
```python
if faturamento > 10000: desconto = faturamento * 0.1
elif faturamento > 5000: desconto = faturamento * 0.05
```
**Depois**
```python
# models/relatorio_model.py
DISCOUNT_TIERS = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))

def calcular_desconto(faturamento: float) -> float:
    for limite, taxa in DISCOUNT_TIERS:
        if faturamento > limite:
            return faturamento * taxa
    return 0.0
```
Efeitos colaterais (e-mail, SMS) saem do controller para um service injetado (`notifier.pedido_criado(...)`).

## T-08 — Injeção de dependência e fim do estado global

**Antes**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(db_path, check_same_thread=False)
    return db_connection
```
**Depois (Flask: conexão por contexto da app)**
```python
from flask import current_app, g

def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app) -> None:
    app.teardown_appcontext(close_db)
```

**Antes (serviço com dependências criadas por dentro)**
```python
class NotificationService:
    def __init__(self):
        self.email_password = 'senha123'
```
**Depois**
```python
class NotificationService:
    def __init__(self, smtp_host: str, smtp_port: int, user: str, password: str, enabled: bool = False):
        ...
# composition root
notifier = NotificationService(**settings.smtp)  # injetado no controller
```

**Node:** o composition root cria `db`, `cache` e `paymentService` e passa para as factories de models e
controllers (`createCheckoutController({ db, paymentService })`). Nada de `let globalCache = {}` exportado.

## T-09 — Transações e integridade referencial

**Antes**
```python
for item in itens:
    cursor.execute(...)            # valida
    if produto is None:
        return {"erro": ...}       # algumas escritas já podem ter acontecido
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
**Depois**
```python
def criar_pedido(db, usuario_id: int, itens: list[dict]) -> dict:
    with db:  # sqlite3: commit no sucesso, rollback em exceção
        produtos = _carregar_produtos(db, [i["produto_id"] for i in itens])  # 1 query
        total = _validar_e_totalizar(produtos, itens)                       # levanta ValidationError
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)", (usuario_id, total)
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, i["produto_id"], i["quantidade"], produtos[i["produto_id"]]["preco"]) for i in itens],
        )
        db.executemany(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            [(i["quantidade"], i["produto_id"], i["quantidade"]) for i in itens],
        )
    return {"pedido_id": pedido_id, "total": total}
```

**Node (sqlite3 promisificado)**
```js
async function withTransaction(db, fn) {
  await db.run('BEGIN');
  try { const result = await fn(); await db.run('COMMIT'); return result; }
  catch (err) { await db.run('ROLLBACK'); throw err; }
}
```
Exclusão de registro pai: apague/arquive filhos na mesma transação (ou use `ON DELETE CASCADE`/
`cascade='all, delete-orphan'` no ORM).

## T-10 — Callbacks aninhados → async/await

**Antes**
```js
this.db.get(sqlCourse, [cid], (err, course) => {
  this.db.get(sqlUser, [e], (err, user) => {
    this.db.run(sqlEnroll, [userId, cid], function (err) {
      self.db.run(sqlPayment, [this.lastID, course.price, status], function (err) { /* ... */ });
    });
  });
});
```
**Depois**
```js
// src/database/connection.js — wrapper promisificado
const run = (sql, params = []) => new Promise((resolve, reject) =>
  raw.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); }));
const get = (sql, params = []) => new Promise((resolve, reject) =>
  raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));
const all = (sql, params = []) => new Promise((resolve, reject) =>
  raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));

// controller
const course = await courseModel.findActiveById(courseId);
const user = await userModel.findByEmail(email);
const { enrollmentId } = await withTransaction(db, async () => { /* run(...) sequenciais */ });
```

## T-11 — N+1 e agregações

**Antes**
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**Depois**
```python
rows = db.execute("""
    SELECT p.id AS pedido_id, i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE p.id IN (SELECT id FROM pedidos WHERE usuario_id = ?)
""", (usuario_id,)).fetchall()
# agrupa em Python por pedido_id preservando o formato de resposta original
```

**ORM (SQLAlchemy)**
```python
# Antes: User.query.get(t.user_id) dentro do loop
tasks = db.session.scalars(
    select(Task).options(joinedload(Task.user), joinedload(Task.category))
).unique().all()

# Antes: 5 queries filter_by(status=...).count()
counts = dict(db.session.execute(select(Task.status, func.count()).group_by(Task.status)).all())
```

**Node:** substitua `courses.forEach(c => db.all(...))` com contadores por uma única query com `LEFT JOIN`
entre `courses`, `enrollments`, `users` e `payments`, agrupando o resultado em JS.

## T-12 — Validação centralizada

**Antes (repetido em criar e atualizar, e quebra com tipo errado)**
```python
if "preco" not in dados: return jsonify({"erro": "Preço é obrigatório"}), 400
if preco < 0: ...
```
**Depois**
```python
# src/validators/produto_validator.py
def validar_produto(dados: dict | None) -> dict:
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, msg in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(msg)
    if not isinstance(dados["preco"], (int, float)) or dados["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    ...
    return {...}  # dados normalizados
```
Preserve as mensagens de erro existentes quando elas fazem parte do contrato.

## T-13 — Error handling centralizado

**Antes**
```python
try:
    ...
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
**Depois (Flask)**
```python
# src/utils/errors.py
class AppError(Exception):
    status_code = 500
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code: self.status_code = status_code

class ValidationError(AppError): status_code = 400
class NotFoundError(AppError): status_code = 404

# src/middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):
            return jsonify({"erro": err.description}), err.code
        app.logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
Use a chave de erro que o projeto já usa (`erro` ou `error`) para não quebrar clientes.

**Depois (Express)**
```js
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(err, req, res, _next) {
  if (err instanceof AppError) return res.status(err.statusCode).send(err.message);
  logger.error(err);
  return res.status(500).send('Erro interno');
}
app.use(errorHandler); // registrado por último
```

## T-14 — Constantes e enums

**Antes**
```python
if novo_status not in ["pendente", "aprovado", "enviado", "entregue", "cancelado"]:
```
**Depois**
```python
class PedidoStatus(str, Enum):
    PENDENTE = "pendente"; APROVADO = "aprovado"; ENVIADO = "enviado"; ENTREGUE = "entregue"; CANCELADO = "cancelado"

STATUS_VALIDOS = frozenset(s.value for s in PedidoStatus)
if novo_status not in STATUS_VALIDOS:
```
Se o projeto já define constantes não usadas (ex.: `VALID_STATUSES` em `utils`), passe a usá-las em vez de
criar novas.

## T-15 — APIs deprecated

**Antes**
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
```
**Depois**
```python
def utcnow() -> datetime:
    """UTC naive, compatível com as colunas DateTime existentes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
user = db.session.get(User, user_id)
```
Mantenha o mesmo tipo de valor (naive vs aware) para não quebrar comparações com dados já gravados.

**Node**
```js
// Antes
const b = new Buffer(pwd);
const { query } = url.parse(req.url, true);
// Depois
const b = Buffer.from(pwd);
const query = Object.fromEntries(new URL(req.url, 'http://localhost').searchParams);
```

## T-16 — Logger

**Antes**
```python
print("ENVIANDO EMAIL: Pedido " + str(pedido_id) + " criado")
```
**Depois**
```python
logger = logging.getLogger(__name__)
logger.info("Pedido criado", extra={"pedido_id": pedido_id})
notifier.pedido_criado(pedido_id, usuario_id)  # a "integração" vira um service
```
Configure o logging uma vez no composition root (`logging.basicConfig(level=settings.log_level)`).
Em Node sem dependência de log, crie `utils/logger.js` com `info/warn/error` sobre `console` para
centralizar o formato.

## T-17 — Limpeza

**Antes**
```js
let u = req.body.usr; let e = req.body.eml; let cc = req.body.card;
```
```python
import os, sys, json, time
def is_admin(self):
    if self.role == 'admin':
        return True
    else:
        return False
```
**Depois**
```js
const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body; // payload mantido
```
```python
def is_admin(self) -> bool:
    return self.role == "admin"
```
Remova imports não usados (verifique com busca textual antes) e funções sem chamador.

---

## Ordem recomendada de execução

1. **Estrutura e config (T-01, T-03, T-08):** cria pastas, config, composition root e conexão injetada.
2. **Segurança (T-02, T-04, T-05, T-06):** queries, endpoints admin, senhas, serialização.
3. **Camadas (T-07, T-12, T-13):** controllers finos, validators, erro central.
4. **Dados (T-09, T-10, T-11):** transações, async, N+1.
5. **Acabamento (T-14, T-15, T-16, T-17).**
6. **Validação** (`validation.md`). Rode um boot rápido depois de cada bloco para não acumular erros.
