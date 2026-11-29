const { ValidationError } = require('../utils/errors');
const { parsePositiveInt } = require('./common');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

// Os nomes do payload (usr, eml, pwd, c_id, card) são contrato público e ficam como estão.
function validateCheckout(body = {}) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body;
    const courseId = parsePositiveInt(rawCourseId);

    if (!isNonEmptyString(usr) || !isNonEmptyString(eml) || !isNonEmptyString(card) || courseId === null) {
        throw new ValidationError();
    }
    if (pwd !== undefined && pwd !== null && typeof pwd !== 'string') {
        throw new ValidationError();
    }

    return { name: usr, email: eml, password: pwd || null, courseId, cardNumber: card };
}

module.exports = { validateCheckout };
