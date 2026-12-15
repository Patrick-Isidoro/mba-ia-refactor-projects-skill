'use strict';

const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;
const SALT_BYTES = 16;
const PREFIX = 'scrypt';

async function hashPassword(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const derived = await scrypt(password, salt, KEY_LENGTH);
    return `${PREFIX}$${salt}$${derived.toString('hex')}`;
}

async function verifyPassword(password, stored) {
    if (typeof password !== 'string' || typeof stored !== 'string') return false;
    const [prefix, salt, expectedHex] = stored.split('$');
    if (prefix !== PREFIX || !salt || !expectedHex) return false;

    const expected = Buffer.from(expectedHex, 'hex');
    const derived = await scrypt(password, salt, expected.length);
    return derived.length === expected.length && crypto.timingSafeEqual(derived, expected);
}

module.exports = { hashPassword, verifyPassword };
