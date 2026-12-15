'use strict';

function createUserModel(db) {
    return {
        /** Inclui o hash (`pass`) porque é usado para verificar a credencial; nunca serializar direto. */
        findByEmail(email) {
            return db.get('SELECT id, name, email, pass FROM users WHERE email = ?', [email]);
        },

        async create({ name, email, passwordHash }) {
            const { lastID } = await db.run(
                'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
            return lastID;
        },

        async deleteById(id) {
            const { changes } = await db.run('DELETE FROM users WHERE id = ?', [id]);
            return changes;
        },
    };
}

module.exports = { createUserModel };
