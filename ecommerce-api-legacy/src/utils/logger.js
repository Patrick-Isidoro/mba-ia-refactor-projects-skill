const LEVELS = { error: 0, warn: 1, info: 2, debug: 3 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (name, stream) => (message, meta) => {
        if (LEVELS[name] > threshold) return;
        const line = `${new Date().toISOString()} ${name.toUpperCase()} ${message}`;
        stream(meta === undefined ? line : `${line} ${meta instanceof Error ? meta.stack : JSON.stringify(meta)}`);
    };
    return {
        error: write('error', console.error),
        warn: write('warn', console.warn),
        info: write('info', console.log),
        debug: write('debug', console.log),
    };
}

module.exports = { createLogger };
