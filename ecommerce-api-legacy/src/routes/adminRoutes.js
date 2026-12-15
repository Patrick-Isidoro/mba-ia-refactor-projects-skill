'use strict';

const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createAdminRoutes({ reportController, guard }) {
    const router = Router();

    router.get('/admin/financial-report', guard, asyncHandler(async (_req, res) => {
        res.json(await reportController.financialReport());
    }));

    return router;
}

module.exports = { createAdminRoutes };
