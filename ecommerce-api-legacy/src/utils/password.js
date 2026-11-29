const crypto = require('crypto');

const KEY_LENGTH = 64;

function hashPassword(password) {
    const salt = crypto.randomBytes(16).toString('hex');
    const derived = crypto.scryptSync(password, salt, KEY_LENGTH).toString('hex');
    return `scrypt$${salt}$${derived}`;
}

function verifyPassword(password, stored) {
    const [scheme, salt, expected] = String(stored || '').split('$');
    if (scheme !== 'scrypt' || !salt || !expected) return false;
    const derived = crypto.scryptSync(password, salt, KEY_LENGTH);
    return crypto.timingSafeEqual(derived, Buffer.from(expected, 'hex'));
}

module.exports = { hashPassword, verifyPassword };
