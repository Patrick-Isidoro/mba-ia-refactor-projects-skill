'use strict';

const { ValidationError } = require('../utils/errors');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

function parseCourseId(value) {
    const id = typeof value === 'string' && /^\d+$/.test(value) ? Number(value) : value;
    return Number.isInteger(id) && id > 0 ? id : null;
}

/**
 * Valida o payload público do checkout (campos `usr`, `eml`, `pwd`, `c_id`, `card` mantidos)
 * e devolve os dados normalizados com nomes legíveis.
 */
function validateCheckout(body) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body || {};

    if (!isNonEmptyString(usr) || !isNonEmptyString(eml)) throw new ValidationError();
    if (pwd !== undefined && pwd !== null && typeof pwd !== 'string') throw new ValidationError();

    const courseId = parseCourseId(rawCourseId);
    if (courseId === null) throw new ValidationError();

    if (typeof card !== 'string') throw new ValidationError();
    const cardNumber = card.replace(/[\s-]/g, '');
    if (!/^\d+$/.test(cardNumber)) throw new ValidationError();

    return {
        name: usr.trim(),
        email: eml.trim(),
        password: pwd || null,
        courseId,
        cardNumber,
    };
}

module.exports = { validateCheckout };
