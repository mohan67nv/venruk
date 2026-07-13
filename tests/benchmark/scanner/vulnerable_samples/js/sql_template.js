const db = require("./db");

async function lookup(userId) {
  return db.query(`SELECT * FROM accounts WHERE id = ${userId}`);
}

module.exports = { lookup };
