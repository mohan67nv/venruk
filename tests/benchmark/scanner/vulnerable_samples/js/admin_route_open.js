const express = require("express");
const app = express();

app.get("/admin/dashboard", (req, res) => {
  res.send("admin panel");
});

module.exports = app;
