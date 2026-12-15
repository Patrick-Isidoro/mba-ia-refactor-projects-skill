'use strict';

const { loadConfig } = require('./config');
const { createLogger } = require('./utils/logger');
const { openDatabase } = require('./database/connection');
const { initSchema } = require('./database/schema');
const { createApp } = require('./createApp');

/** Composition root: config → logger → banco → app → listen. */
async function main() {
    const config = loadConfig();
    const logger = createLogger(config.logLevel);

    const db = await openDatabase(config.dbPath);
    await initSchema(db, { seedUserPassword: config.seedUserPassword });

    if (!config.adminToken) {
        logger.warn('ADMIN_TOKEN não configurado: rotas administrativas responderão 403.');
    }

    const app = createApp({ db, config, logger });
    app.listen(config.port, config.host, () => {
        logger.info(`LMS API rodando em http://${config.host}:${config.port} (${config.nodeEnv})`);
    });
}

main().catch((err) => {
    console.error('Falha ao iniciar a aplicação', err);
    process.exit(1);
});
