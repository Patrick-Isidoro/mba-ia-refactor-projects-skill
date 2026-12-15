'use strict';

const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createUserRoutes({ userController, guard }) {
    const router = Router();

    router.delete('/users/:id', guard, asyncHandler(async (req, res) => {
        await userController.remove(req.params.id);
        res.send('Usuário deletado, junto com suas matrículas e pagamentos.');
    }));

    return router;
}

module.exports = { createUserRoutes };
