'use strict';

const express = require('express');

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
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createAdminRoutes } = require('./routes/adminRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { requireAdmin } = require('./middlewares/requireAdmin');
const { createErrorHandler } = require('./middlewares/errorHandler');

/** Factory da aplicação: recebe banco, config e logger já criados e monta todas as camadas. */
function createApp({ db, config, logger, paymentGateway }) {
    const models = {
        userModel: createUserModel(db),
        courseModel: createCourseModel(db),
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
        reportModel: createReportModel(db),
    };
    const gateway = paymentGateway || createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const checkoutController = createCheckoutController({ db, ...models, paymentGateway: gateway });
    const reportController = createReportController(models);
    const userController = createUserController({ db, ...models });
    const guard = requireAdmin({ adminToken: config.adminToken });

    const app = express();
    app.use(express.json());
    app.use('/api', createCheckoutRoutes({ checkoutController }));
    app.use('/api', createAdminRoutes({ reportController, guard }));
    app.use('/api', createUserRoutes({ userController, guard }));
    app.use(createErrorHandler(logger));

    return app;
}

module.exports = { createApp };
