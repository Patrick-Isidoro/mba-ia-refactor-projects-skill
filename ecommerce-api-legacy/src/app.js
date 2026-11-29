const express = require('express');
const { loadConfig } = require('./config');
const { openDatabase } = require('./database/connection');
const { initSchema, seed } = require('./database/schema');
const { createLogger } = require('./utils/logger');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createReportModel } = require('./models/reportModel');
const { createPaymentGateway } = require('./services/paymentGateway');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const { checkoutRoutes } = require('./routes/checkoutRoutes');
const { adminRoutes } = require('./routes/adminRoutes');
const { userRoutes } = require('./routes/userRoutes');
const { createAdminAuth } = require('./middlewares/adminAuth');
const { createErrorHandler } = require('./middlewares/errorHandler');

// Composition root: recebe as dependências prontas e monta a app.
function createApp({ db, config, logger }) {
    const userModel = createUserModel(db);
    const paymentGateway = createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });
    const adminAuth = createAdminAuth(config.adminToken);

    const checkoutController = createCheckoutController({
        db,
        userModel,
        courseModel: createCourseModel(db),
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
        paymentGateway,
    });
    const reportController = createReportController({ reportModel: createReportModel(db) });
    const userController = createUserController({ db, userModel });

    const app = express();
    app.use(express.json());
    app.use('/api', checkoutRoutes({ checkoutController }));
    app.use('/api', adminRoutes({ reportController, adminAuth }));
    app.use('/api', userRoutes({ userController, adminAuth }));
    app.use(createErrorHandler(logger));
    return app;
}

async function start() {
    const config = loadConfig();
    const logger = createLogger(config.logLevel);
    const db = openDatabase(config.dbPath);

    await initSchema(db);
    if (config.seedDatabase) await seed(db);
    if (!config.adminToken) logger.warn('ADMIN_TOKEN não configurado; rotas administrativas responderão 403');

    createApp({ db, config, logger }).listen(config.port, () => {
        logger.info(`LMS API rodando na porta ${config.port}`);
    });
}

if (require.main === module) {
    start().catch((err) => {
        console.error(err);
        process.exit(1);
    });
}

module.exports = { createApp, start };
