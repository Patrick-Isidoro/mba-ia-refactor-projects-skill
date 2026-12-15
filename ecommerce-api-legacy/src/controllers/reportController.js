'use strict';

function createReportController({ reportModel }) {
    return {
        financialReport() {
            return reportModel.financialReport();
        },
    };
}

module.exports = { createReportController };
