function createReportController({ reportModel }) {
    return {
        financialReport: () => reportModel.financialReport(),
    };
}

module.exports = { createReportController };
