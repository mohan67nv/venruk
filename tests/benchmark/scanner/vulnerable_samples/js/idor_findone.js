const mongoose = require("mongoose");
const User = mongoose.model("User");

async function getUser(req, res) {
  const row = await User.findOne(req.params.id);
  res.json(row);
}

module.exports = { getUser };
