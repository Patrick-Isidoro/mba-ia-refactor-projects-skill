// Configuração lida do ambiente. Segredos não têm default real: sem eles, a funcionalidade fica desligada.
function loadConfig(env = process.env) {
    return Object.freeze({
        port: Number(env.PORT || 3000),
        dbPath: env.DB_PATH || ':memory:',
        seedDatabase: (env.SEED_DB || 'true').toLowerCase() === 'true',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        adminToken: env.ADMIN_TOKEN || '',
        logLevel: env.LOG_LEVEL || 'info',
    });
}

module.exports = { loadConfig };
