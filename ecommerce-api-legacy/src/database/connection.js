const sqlite3 = require('sqlite3');

// Wrapper com Promises sobre o driver de callbacks do sqlite3.
function openDatabase(path) {
    const raw = new sqlite3.Database(path);

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function (err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
    const exec = (sql) => new Promise((resolve, reject) => {
        raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    });
    const close = () => new Promise((resolve, reject) => {
        raw.close((err) => (err ? reject(err) : resolve()));
    });

    // Uma conexão só aceita uma transação por vez: as escritas entram numa fila.
    let queue = Promise.resolve();
    const transaction = (fn) => {
        const result = queue.then(async () => {
            await run('BEGIN');
            try {
                const value = await fn();
                await run('COMMIT');
                return value;
            } catch (err) {
                await run('ROLLBACK');
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    return { run, get, all, exec, close, transaction };
}

module.exports = { openDatabase };
