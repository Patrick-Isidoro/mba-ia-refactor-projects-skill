const { NotFoundError, PaymentDeniedError } = require('../utils/errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');
const { hashPassword } = require('../utils/password');

function createCheckoutController({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway }) {
    return {
        // Recebe o payload já validado; devolve o id da matrícula criada.
        async checkout({ name, email, password, courseId, cardNumber }) {
            const course = await courseModel.findActiveById(courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');

            const status = await paymentGateway.charge({ cardNumber, amount: course.price });
            if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError();

            return db.transaction(async () => {
                const existing = await userModel.findByEmail(email);
                const userId = existing
                    ? existing.id
                    : await userModel.create({ name, email, passwordHash: password ? hashPassword(password) : null });

                const enrollmentId = await enrollmentModel.create({ userId, courseId });
                await paymentModel.create({ enrollmentId, amount: course.price, status });
                await auditLogModel.record(`Checkout curso ${courseId} por ${userId}`);
                return { enrollmentId };
            });
        },
    };
}

module.exports = { createCheckoutController };
