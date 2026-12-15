'use strict';

const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../utils/constants');

const maskCard = (cardNumber) => `****${cardNumber.slice(-4)}`;

/**
 * Gateway de pagamento simulado. A chave é injetada pela configuração e nunca é logada;
 * do cartão só os 4 últimos dígitos aparecem no log.
 */
function createPaymentGateway({ apiKey, logger }) {
    return {
        async charge({ cardNumber, amount }) {
            logger.info(`Processando pagamento de ${amount} no cartão ${maskCard(cardNumber)}`, {
                gatewayConfigured: Boolean(apiKey),
            });
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway };
