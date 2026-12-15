'use strict';

const LEVELS = { debug: 10, info: 20, warn: 30, error: 40, silent: 100 };

/** Logger mínimo com níveis, sobre o console. Nunca recebe senha, cartão completo ou chave. */
function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;

    const write = (name, stream) => (message, meta) => {
        if (LEVELS[name] < threshold) return;
        const line = `[${new Date().toISOString()}] ${name.toUpperCase()} ${message}`;
        if (meta === undefined) stream(line);
        else stream(line, meta);
    };

    return {
        debug: write('debug', console.log),
        info: write('info', console.log),
        warn: write('warn', console.warn),
        error: write('error', console.error),
    };
}

module.exports = { createLogger };
