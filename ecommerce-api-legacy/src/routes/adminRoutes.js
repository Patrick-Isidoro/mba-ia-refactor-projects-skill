const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function adminRoutes({ reportController, adminAuth }) {
    const router = express.Router();

    router.get('/admin/financial-report', adminAuth, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport());
    }));

    return router;
}

module.exports = { adminRoutes };
