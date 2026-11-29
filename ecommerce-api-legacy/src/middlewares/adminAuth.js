const crypto = require('crypto');
const { ForbiddenError } = require('../utils/errors');

const digest = (value) => crypto.createHash('sha256').update(String(value)).digest();

// Sem ADMIN_TOKEN configurado, as rotas administrativas ficam desligadas (403).
function createAdminAuth(adminToken) {
    return (req, res, next) => {
        const provided = req.get('x-admin-token') || '';
        if (!adminToken || !crypto.timingSafeEqual(digest(provided), digest(adminToken))) {
            return next(new ForbiddenError());
        }
        next();
    };
}

module.exports = { createAdminAuth };
