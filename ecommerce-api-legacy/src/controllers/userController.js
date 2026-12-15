'use strict';

const { ValidationError } = require('../utils/errors');

function createUserController({ db, userModel, enrollmentModel, paymentModel, auditLogModel }) {
    return {
        /** Remove o usuário com pagamentos e matrículas na mesma transação (sem órfãos). */
        async remove(rawId) {
            const id = /^\d+$/.test(String(rawId)) ? Number(rawId) : null;
            if (!id) throw new ValidationError();

            await db.transaction(async () => {
                await paymentModel.deleteByUserId(id);
                await enrollmentModel.deleteByUserId(id);
                const removed = await userModel.deleteById(id);
                if (removed) await auditLogModel.record(`Usuário ${id} removido`);
            });
        },
    };
}

module.exports = { createUserController };
