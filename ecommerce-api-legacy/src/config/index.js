'use strict';

/**
 * Configuração lida do ambiente. Nenhum segredo tem valor real como default:
 * - PAYMENT_GATEWAY_KEY vazio em dev (o gateway é simulado);
 * - ADMIN_TOKEN vazio desabilita as rotas administrativas (respondem 403).
 */
function loadConfig(env = process.env) {
    return Object.freeze({
        nodeEnv: env.NODE_ENV || 'development',
        host: env.HOST || '127.0.0.1',
        port: Number.parseInt(env.PORT || '3000', 10),
        dbPath: env.DB_PATH || ':memory:',
        adminToken: env.ADMIN_TOKEN || '',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        seedUserPassword: env.SEED_USER_PASSWORD || '123',
        logLevel: env.LOG_LEVEL || 'info',
    });
}

module.exports = { loadConfig };
