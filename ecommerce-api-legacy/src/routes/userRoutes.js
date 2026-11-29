const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { validateUserId } = require('../validators/userValidator');

function userRoutes({ userController, adminAuth }) {
    const router = express.Router();

    router.delete('/users/:id', adminAuth, asyncHandler(async (req, res) => {
        await userController.deleteUser(validateUserId(req.params.id));
        res.send('Usuário deletado, junto com suas matrículas e pagamentos.');
    }));

    return router;
}

module.exports = { userRoutes };
