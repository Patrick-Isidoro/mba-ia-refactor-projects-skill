# Análise de Projeto — Heurísticas da Fase 1

Objetivo: descrever o projeto com fatos verificáveis (linguagem, framework, banco, domínio, arquitetura,
endpoints) antes de julgá-lo. Tudo aqui é detecção por sinal; não presuma a stack.

## 1. Linguagem e gerenciador de dependências

| Sinal (arquivo na raiz ou subpasta) | Linguagem | Onde ler versões |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python | pins `pkg==x.y.z`; `requires-python` |
| `package.json`, `*.js`, `*.ts`, `*.mjs`, `*.cjs` | JavaScript / TypeScript | `dependencies`, `engines.node` |
| `go.mod` | Go | diretiva `go` e `require` |
| `pom.xml`, `build.gradle(.kts)` | Java / Kotlin | `<dependency>` / `implementation` |
| `Gemfile` | Ruby | `gem 'x', '~> y'` |
| `composer.json` | PHP | `require` |
| `*.csproj` | C# | `<PackageReference>` |

Se houver mais de um, a linguagem principal é a do entry point e da maioria das linhas de código-fonte.
TypeScript só se houver `tsconfig.json` ou arquivos `.ts` no código-fonte.

## 2. Framework

| Sinal no código ou manifesto | Framework |
|---|---|
| `from flask import Flask`, `Flask(__name__)`, `Blueprint(` | Flask |
| `FastAPI()`, `APIRouter(` | FastAPI |
| `manage.py`, `INSTALLED_APPS`, `urls.py` | Django |
| `require('express')` / `import express`, `express()`, `app.get(` | Express |
| `@nestjs/core`, decorators `@Controller()` | NestJS |
| `fastify(` | Fastify |
| `gin.Default()`, `echo.New()` | Gin / Echo (Go) |
| `@SpringBootApplication`, `@RestController` | Spring Boot |
| `Rails.application`, `config/routes.rb` | Rails |

Versão: a do manifesto (`flask==3.1.1`, `"express": "^4.18.2"`). Se o manifesto usa range (`^4.18.2`),
reporte o range e, se existir lockfile, a versão resolvida.

Dependências relevantes: liste só as que influenciam arquitetura ou segurança (ORM, driver de banco, CORS,
validação, auth, HTTP client). Não liste dependências transitivas.

## 3. Banco de dados e persistência

| Sinal | Banco / estilo de acesso |
|---|---|
| `sqlite3.connect(`, `require('sqlite3')`, `new sqlite3.Database(` | SQLite, SQL cru |
| `':memory:'` no connect | SQLite em memória (dados somem ao reiniciar) |
| `SQLALCHEMY_DATABASE_URI`, `db.Model`, `flask_sqlalchemy` | ORM SQLAlchemy |
| `psycopg2`, `pg`, `postgres://` | PostgreSQL |
| `pymysql`, `mysql2` | MySQL |
| `mongoose`, `pymongo` | MongoDB |
| `prisma`, `sequelize`, `typeorm`, `knex` | ORM/Query builder Node |

Tabelas: extraia de `CREATE TABLE <nome>`, `__tablename__ = '<nome>'`, `class X(db.Model)` (nome derivado),
`mongoose.model('<Nome>'`, migrations ou `schema.prisma`.

## 4. Domínio de negócio

Infira a partir de três fontes, nesta ordem de confiança:

1. **Nomes de tabelas/entidades** (`produtos`, `pedidos` → e-commerce; `tasks`, `categories` → gestão de
   tarefas; `courses`, `enrollments`, `payments` → LMS/plataforma de cursos com checkout).
2. **Rotas** (`/checkout`, `/relatorios/vendas`, `/tasks/stats`).
3. **README e mensagens de log** (`"Bem-vindo à API da Loja"`).

Escreva o domínio como `<Tipo> API (<entidades principais>)`, ex.: `E-commerce API (produtos, pedidos, usuários)`.

## 5. Mapeamento da arquitetura atual

Para cada arquivo-fonte, anote quais responsabilidades ele contém:

| Responsabilidade | Sinais |
|---|---|
| **Roteamento (View/Route)** | `@app.route`, `add_url_rule`, `Blueprint`, `app.get/post(`, `router.` |
| **Controle de fluxo (Controller)** | lê `request`, valida entrada, chama dados, monta resposta/status |
| **Regra de negócio** | cálculos (totais, descontos), máquinas de estado (status), decisões de domínio |
| **Acesso a dados (Model)** | SQL, `cursor.execute`, `db.session`, `Model.query`, `db.run/get/all` |
| **Configuração** | `app.config[...]`, objetos `config`, portas, chaves, URIs |
| **Infra/integração** | SMTP, gateways de pagamento, cache, filas |
| **Bootstrap** | criação da app, registro de rotas, `listen`/`run` |

Classifique:

- **Monolítica** — um ou poucos arquivos acumulam 3+ responsabilidades (ex.: uma classe que cria o banco,
  registra rotas e processa pagamento; ou `models.py` com SQL + regra + formatação de 4 domínios). Não há
  pastas por camada.
- **Parcialmente em camadas** — existem pastas como `models/`, `routes/`, `services/`, mas as fronteiras vazam:
  rotas com regra de negócio e queries, models sem regra, services com credenciais, utils não usados.
- **Em camadas** — cada camada tem responsabilidade única e as dependências apontam para dentro
  (rotas → controllers → models). Raro em projeto legado; mesmo assim audite.

Justifique a classificação em uma linha citando o arquivo mais problemático.

## 6. Entry point e execução

| Sinal | Entry point |
|---|---|
| `if __name__ == "__main__": app.run(` | arquivo Python que contém o bloco |
| `"main"` / `"scripts.start"` no `package.json` | arquivo apontado |
| `app.listen(`, `server.listen(` | arquivo que contém o listen |

Registre também: porta (literal no código ou config), scripts auxiliares (ex.: `seed.py` que precisa rodar
antes do boot) e se o banco é criado automaticamente no boot.

## 7. Inventário de endpoints

Liste **todas** as rotas em uma tabela, porque a Fase 3 valida contra ela:

| Método | Rota | Handler (arquivo:linha) | Observação |
|---|---|---|---|
| GET | `/produtos` | `controllers.py:5` | — |
| POST | `/admin/query` | `app.py:59` | executa SQL arbitrário |

Inclua rotas registradas fora do arquivo principal (Blueprints, `router.use`, rotas em `setupRoutes`).
Conte rotas com mesmo path e métodos diferentes como endpoints distintos.

## 8. Contagem de arquivos e linhas

Conte apenas código-fonte da aplicação (`.py`, `.js`, `.ts`, etc.), excluindo os diretórios ignorados pelo
SKILL.md, manifestos e arquivos de exemplo (`api.http`). Arquivos `__init__.py` vazios ou de uma linha
contam como arquivos, mas mencione isso se inflarem o total. Use `wc -l` (ou equivalente) para as linhas.
