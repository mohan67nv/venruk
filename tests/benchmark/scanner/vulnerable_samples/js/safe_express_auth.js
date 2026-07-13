const express = require("express");
const router = express.Router();

function auth(req, res, next) {
  next();
}

router.post("/users", auth, (req, res) => {
  res.json({ ok: true });
});

module.exports = router;
