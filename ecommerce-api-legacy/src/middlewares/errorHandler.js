'use strict';

const { AppError } = require('../utils/errors');

/** Encaminha rejeições de handlers async para o errorHandler. */
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

/**
 * Handler central. Mantém o formato texto das respostas de erro da API original;
 * erros inesperados são logados com stack e devolvem mensagem genérica.
 */
function createErrorHandler(logger) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, _next) => {
        if (err instanceof AppError) return res.status(err.statusCode).send(err.message);
        if (err.type === 'entity.parse.failed') return res.status(400).send('Bad Request');

        logger.error(`Erro não tratado em ${req.method} ${req.path}`, err);
        return res.status(500).send('Erro interno');
    };
}

module.exports = { asyncHandler, createErrorHandler };
