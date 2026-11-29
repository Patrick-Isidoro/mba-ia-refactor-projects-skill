const { ValidationError } = require('../utils/errors');
const { parsePositiveInt } = require('./common');

function validateUserId(rawId) {
    const id = parsePositiveInt(rawId);
    if (id === null) throw new ValidationError();
    return id;
}

module.exports = { validateUserId };
