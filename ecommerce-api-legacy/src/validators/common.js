// Aceita inteiro positivo como número ou string só de dígitos (ex.: parâmetro de rota).
function parsePositiveInt(value) {
    const parsed = typeof value === 'string' && /^\d+$/.test(value) ? Number(value) : value;
    return Number.isInteger(parsed) && parsed > 0 ? parsed : null;
}

module.exports = { parsePositiveInt };
