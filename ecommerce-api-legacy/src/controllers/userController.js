function createUserController({ db, userModel }) {
    return {
        // Exclusão idempotente: id inexistente também conta como sucesso (contrato original).
        deleteUser: (id) => db.transaction(() => userModel.deleteById(id)),
    };
}

module.exports = { createUserController };
