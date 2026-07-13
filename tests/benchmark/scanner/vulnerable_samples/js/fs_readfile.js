const fs = require("fs");

function readUserFile(userPath) {
  return fs.readFile(userPath, "utf8");
}

module.exports = { readUserFile };
