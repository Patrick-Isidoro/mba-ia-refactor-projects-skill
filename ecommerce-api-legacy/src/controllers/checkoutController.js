'use strict';

const { NotFoundError, PaymentDeclinedError, UnauthorizedError, ValidationError } = require('../utils/errors');
const { PAYMENT_STATUS } = require('../utils/constants');
const { hashPassword, verifyPassword } = require('../utils/password');

/**
 * Caso de uso de checkout: identidade → curso → cobrança → matrícula + pagamento + auditoria
 * numa única transação.
 */
function createCheckoutController({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway }) {
    /**
     * Prova de identidade (T-18): conta existente só é usada com a senha correta.
     * Conta nova exige senha (sem default). Nenhuma escrita acontece aqui.
     */
    async function resolveBuyer({ name, email, password }) {
        const existing = await userModel.findByEmail(email);
        if (existing) {
            const valid = password !== null && await verifyPassword(password, existing.pass);
            if (!valid) throw new UnauthorizedError('Credenciais inválidas');
            return { userId: existing.id, newUser: null };
        }
        if (password === null) throw new ValidationError();
        return { userId: null, newUser: { name, email, passwordHash: await hashPassword(password) } };
    }

    /** Dentro da transação: se outro checkout criou a conta nesse meio-tempo, exige a credencial dela. */
    async function createBuyer(newUser) {
        if (await userModel.findByEmail(newUser.email)) throw new UnauthorizedError('Credenciais inválidas');
        return userModel.create(newUser);
    }

    return {
        async checkout(input) {
            const course = await courseModel.findActiveById(input.courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');

            const buyer = await resolveBuyer(input);

            const status = await paymentGateway.charge({ cardNumber: input.cardNumber, amount: course.price });
            if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

            const enrollmentId = await db.transaction(async () => {
                const userId = buyer.userId ?? await createBuyer(buyer.newUser);
                const newEnrollmentId = await enrollmentModel.create({ userId, courseId: course.id });
                await paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status });
                await auditLogModel.record(`Checkout curso ${course.id} por ${userId}`);
                return newEnrollmentId;
            });

            return { enrollmentId };
        },
    };
}

module.exports = { createCheckoutController };
