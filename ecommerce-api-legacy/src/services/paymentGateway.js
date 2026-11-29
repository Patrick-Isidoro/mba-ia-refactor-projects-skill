const { PAYMENT_STATUS } = require('../models/paymentModel');

// Gateway simulado: cartões que começam com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

function maskCard(cardNumber) {
    return `****${cardNumber.slice(-4)}`;
}

function createPaymentGateway({ apiKey, logger }) {
    if (!apiKey) logger.warn('PAYMENT_GATEWAY_KEY não configurada; usando gateway simulado');

    return {
        async charge({ cardNumber, amount }) {
            logger.info('Processando pagamento', { card: maskCard(cardNumber), amount });
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway, APPROVED_CARD_PREFIX };
