'use strict';

const { PAYMENT_STATUS, UNKNOWN_STUDENT } = require('../utils/constants');

const FINANCIAL_ROWS_SQL = `
    SELECT c.id      AS course_id,
           c.title   AS course_title,
           e.id      AS enrollment_id,
           u.name    AS student_name,
           p.amount  AS payment_amount,
           p.status  AS payment_status
    FROM courses c
    LEFT JOIN enrollments e ON e.course_id = c.id
    LEFT JOIN users u       ON u.id = e.user_id
    LEFT JOIN payments p    ON p.enrollment_id = e.id
    ORDER BY c.id, e.id
`;

/**
 * Regra de faturamento: receita = soma dos pagamentos PAID; cada matrícula aparece como aluno
 * com o valor pago (0 se não houver pagamento). Mantém o formato `{ course, revenue, students }`.
 */
function buildFinancialReport(rows) {
    const byCourse = new Map();

    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const entry = byCourse.get(row.course_id);
        if (row.payment_status === PAYMENT_STATUS.PAID) entry.revenue += row.payment_amount;
        entry.students.push({
            student: row.student_name ?? UNKNOWN_STUDENT,
            paid: row.payment_amount ?? 0,
        });
    }

    return [...byCourse.values()];
}

function createReportModel(db) {
    return {
        async financialReport() {
            return buildFinancialReport(await db.all(FINANCIAL_ROWS_SQL));
        },
    };
}

module.exports = { createReportModel, buildFinancialReport };
