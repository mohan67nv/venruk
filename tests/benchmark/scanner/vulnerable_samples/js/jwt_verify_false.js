const jwt = require("jsonwebtoken");

function decodeToken(token) {
  return jwt.verify(token, process.env.JWT_SECRET, { verify: false });
}

module.exports = { decodeToken };
