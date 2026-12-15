'use strict';

const crypto = require('crypto');
const { ForbiddenError, UnauthorizedError } = require('../utils/errors');

function extractToken(req) {
    const header = req.get('authorization') || '';
    if (header.startsWith('Bearer ')) return header.slice('Bearer '.length).trim();
    return (req.get('x-admin-token') || '').trim();
}

function safeEqual(a, b) {
    const left = Buffer.from(a);
    const right = Buffer.from(b);
    return left.length === right.length && crypto.timingSafeEqual(left, right);
}

/**
 * Guard dos endpoints críticos (T-04). A API não tem login, então a credencial é o ADMIN_TOKEN
 * do ambiente, enviado em `Authorization: Bearer <token>` ou `X-Admin-Token`.
 * Sem token → 401; token inválido ou ADMIN_TOKEN não configurado → 403.
 */
function requireAdmin({ adminToken }) {
    return (req, _res, next) => {
        const provided = extractToken(req);
        if (!provided) return next(new UnauthorizedError());
        if (!adminToken || !safeEqual(provided, adminToken)) return next(new ForbiddenError());
        return next();
    };
}

module.exports = { requireAdmin };
