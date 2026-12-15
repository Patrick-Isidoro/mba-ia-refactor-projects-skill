'use strict';

const sqlite3 = require('sqlite3');

/**
 * Abre o SQLite e devolve uma fachada baseada em Promises (get/all/run/exec/transaction/close).
 * As transações são serializadas por uma fila: a conexão é única, então duas transações
 * concorrentes nunca podem se intercalar.
 */
function openDatabase(filename) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(filename, (err) => {
            if (err) return reject(err);
            resolve(wrap(raw));
        });
    });
}

function wrap(raw) {
    let queue = Promise.resolve();

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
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

    async function runInTransaction(work) {
        await run('BEGIN IMMEDIATE');
        try {
            const result = await work();
            await run('COMMIT');
            return result;
        } catch (err) {
            await run('ROLLBACK').catch(() => {});
            throw err;
        }
    }

    /** Executa `work` dentro de BEGIN/COMMIT, com ROLLBACK em qualquer erro. */
    function transaction(work) {
        const result = queue.then(() => runInTransaction(work));
        queue = result.catch(() => {});
        return result;
    }

    return { run, get, all, exec, close, transaction };
}

module.exports = { openDatabase };
