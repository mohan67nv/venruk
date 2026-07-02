const { exec } = require("child_process");

function runUserCommand(cmd) {
  exec(cmd, (err, stdout) => {
    console.log(stdout);
  });
}

module.exports = { runUserCommand };
